"""Specialized processing functions for all2md CLI.

This module contains focused processing functions extracted from the main()
function to improve maintainability and testability.
"""

#  Copyright (c) 2025 Tom Villani, Ph.D.

import argparse
import functools
import json
import logging
import os
import platform
import pydoc
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import fields, is_dataclass
from pathlib import Path
from typing import Any, TypedDict, cast

from all2md.api import convert, from_ast, to_ast, to_markdown
from all2md.ast.nodes import Comment, Document, Heading, Node, Text, ThematicBreak
from all2md.ast.nodes import Document as ASTDocument
from all2md.ast.transforms import TERMINAL_UNSAFE_CHARACTERS

# Import detection/dry-run functions from submodule
from all2md.cli._processors_detect import process_detect_only
from all2md.cli._processors_detect import process_dry_run as _process_dry_run_impl
from all2md.cli.builder import (
    EXIT_ERROR,
    EXIT_INPUT_ERROR,
    EXIT_SUCCESS,
    DynamicCLIBuilder,
    get_exit_code_for_exception,
)
from all2md.cli.config import RETIRED_CONFIG_SECTIONS, SUBCOMMAND_CONFIG_SECTIONS, load_config_with_priority
from all2md.cli.input_items import CLIInputItem
from all2md.cli.output import should_use_rich_output
from all2md.cli.packaging import create_package_from_conversions
from all2md.cli.presets import apply_preset
from all2md.cli.progress import ProgressContext, SummaryRenderer, create_progress_context_callback
from all2md.constants import NEAR_SOURCE_ATTACHMENT_DIRNAME, DocumentFormat
from all2md.converter_registry import registry
from all2md.exceptions import All2MdError, DependencyError
from all2md.options.terminal import ClickableLinks
from all2md.transforms import AddHeadingIdsTransform, GenerateTocTransform
from all2md.transforms import transform_registry as transform_registry
from all2md.utils.input_sources import RemoteInputOptions

logger = logging.getLogger(__name__)


def extract_sections_from_document(doc: Document, extract_spec: str) -> Document:
    """Extract specific sections from a document based on extraction specification.

    This function is a thin wrapper around the extract_sections() utility from
    document_utils, maintained for backward compatibility.

    Parameters
    ----------
    doc : Document
        Source document to extract sections from
    extract_spec : str
        Extraction specification:
        - Name pattern: "Introduction", "Intro*", "*Results*" (uses fnmatch)
        - Single index: "#:1" (1-based)
        - Range: "#:1-3" (1-based, inclusive)
        - Multiple: "#:1,3,5" (1-based)
        - Open-ended: "#:3-" (from 3 to end)

    Returns
    -------
    Document
        New document containing only extracted sections, with ThematicBreak separators

    Raises
    ------
    ValueError
        If extraction spec is invalid or no matching sections found

    Examples
    --------
    >>> doc = Document(children=[...])
    >>> extracted = extract_sections_from_document(doc, "Introduction")
    >>> extracted = extract_sections_from_document(doc, "#:1-3")
    >>> extracted = extract_sections_from_document(doc, "Chapter*")

    """
    from all2md.ast.sections import extract_sections

    # Use the enhanced extract_sections utility
    return extract_sections(doc, extract_spec, case_sensitive=False, combine=True)


def generate_outline_from_document(
    doc: Document,
    max_level: int = 6,
    *,
    line_numbers: bool = False,
    rendered_markdown: str | None = None,
) -> str:
    """Generate a markdown-formatted outline from document headings.

    Parameters
    ----------
    doc : Document
        Source document to extract outline from
    max_level : int
        Maximum heading level to include (1-6, default: 6)
    line_numbers : bool, default False
        If True, prefix each heading with the 1-based line number it occupies
        in the rendered Markdown (see ``rendered_markdown``). This gives callers
        a heading -> line map to feed back into ``--extract line:X-Y``.
    rendered_markdown : str, optional
        Markdown rendering of ``doc``, used to resolve line numbers. Required
        when ``line_numbers`` is True.

    Returns
    -------
    str
        Markdown-formatted outline with nested list structure

    Examples
    --------
    >>> doc = Document(children=[...])
    >>> outline = generate_outline_from_document(doc, max_level=3)
    >>> print(outline)
    * Introduction
      * Background
        * Related Work
    * Methods
      * Data Collection

    With line numbers:
        >>> print(generate_outline_from_document(doc, line_numbers=True, rendered_markdown=md))
         1: * Introduction
         5:   * Background
        12: * Methods

    """
    from all2md.ast.sections import get_all_sections

    if not line_numbers:
        # Get all sections from document
        sections = get_all_sections(doc, min_level=1, max_level=max_level)

        if not sections:
            return "No headings found in document"

        # Build markdown list with proper indentation
        lines = []
        for section in sections:
            # Calculate indentation: 2 spaces per level beyond first
            indent = "  " * (section.level - 1)

            # Get heading text
            heading_text = section.get_heading_text()

            # Format as markdown list item
            lines.append(f"{indent}* {heading_text}")

        return "\n".join(lines)

    # Line-numbered outline: map every heading (full level range) to its line in
    # the rendered Markdown, then display those at or above max_level. Using the
    # full range keeps the mapping aligned one-to-one with the rendered headings.
    from all2md.ast.line_map import map_sections_to_lines

    all_sections = get_all_sections(doc, min_level=1, max_level=6)

    if not all_sections:
        return "No headings found in document"

    line_map = map_sections_to_lines(all_sections, rendered_markdown or "")
    paired = zip(all_sections, line_map, strict=True)
    displayed = [(section, ln) for section, ln in paired if section.level <= max_level]

    width = max((len(str(ln)) for _section, ln in displayed if ln is not None), default=1)

    lines = []
    for section, ln in displayed:
        indent = "  " * (section.level - 1)
        # Unmappable headings (rare) show "?" instead of a misleading number.
        gutter = f"{ln:>{width}}: " if ln is not None else f"{'?':>{width}}: "
        lines.append(f"{gutter}{indent}* {section.get_heading_text()}")

    return "\n".join(lines)


# Prefix that selects content by output line range, e.g. ``--extract line:10-25``.
LINE_EXTRACT_PREFIX = "line:"


def is_line_extract_spec(extract_spec: str | None) -> bool:
    """Return True when an --extract spec selects by output line range."""
    return isinstance(extract_spec, str) and extract_spec.strip().lower().startswith(LINE_EXTRACT_PREFIX)


def _render_reference_markdown(doc: Document, effective_options: dict[str, Any]) -> str:
    """Render ``doc`` to Markdown to serve as the line-number reference frame."""
    rendered = from_ast(doc, cast(DocumentFormat, "markdown"), **renderer_kwargs_for(effective_options, "markdown"))
    assert isinstance(rendered, str), "Markdown renderer should return str"
    return rendered


def _render_doc(
    doc: Document,
    render_target: str,
    effective_options: dict[str, Any],
    terminal_options: Any = None,
) -> Any:
    """Render ``doc`` to ``render_target``, or to the terminal when ``terminal_options`` is given.

    With ``terminal_options`` (``--rich`` on a Markdown target), ``render_target``
    stays ``markdown`` everywhere else: it is the frame line numbers refer to.
    """
    if terminal_options is not None:
        return from_ast(doc, cast(DocumentFormat, "terminal"), renderer_options=terminal_options)
    return from_ast(doc, cast(DocumentFormat, render_target), **renderer_kwargs_for(effective_options, render_target))


def _outline_document(doc: Document, max_level: int) -> Document:
    """Build the outline as a nested bullet list of the headings, formatting kept.

    The terminal counterpart of :func:`generate_outline_from_document`. A heading
    that skips levels nests one level under the heading before it.
    """
    from all2md.ast.nodes import List as ASTList
    from all2md.ast.nodes import ListItem, Paragraph
    from all2md.ast.sections import get_all_sections

    sections = get_all_sections(doc, min_level=1, max_level=max_level)
    if not sections:
        return Document(children=[Paragraph(content=[Text(content="No headings found in document")])])

    root = ASTList(ordered=False, items=[])
    # (level of the items in this list, the list); the root takes the first level it sees.
    stack: list[tuple[int | None, ASTList]] = [(None, root)]
    for section in sections:
        while len(stack) > 1 and (stack[-1][0] or 0) > section.level:
            stack.pop()
        level, target = stack[-1]
        if level is None:
            stack[-1] = (section.level, target)
        elif section.level > level and target.items:
            parent = target.items[-1]
            last_child = parent.children[-1] if parent.children else None
            if isinstance(last_child, ASTList):
                target = last_child
            else:
                target = ASTList(ordered=False, items=[])
                parent.children.append(target)
            stack.append((section.level, target))
        target.items.append(ListItem(children=[Paragraph(content=list(section.heading.content))]))
    return Document(children=[root])


def _outline_output(
    doc: Document,
    max_level: int,
    line_numbers: bool,
    effective_options: dict[str, Any],
) -> str:
    """Produce outline text, optionally annotated with output line numbers."""
    rendered_markdown = _render_reference_markdown(doc, effective_options) if line_numbers else None
    return generate_outline_from_document(
        doc, max_level=max_level, line_numbers=line_numbers, rendered_markdown=rendered_markdown
    )


def _extraction_output(
    doc: Document,
    extract_specs: list[str],
    render_target: str,
    line_numbers: bool,
    effective_options: dict[str, Any],
    transforms: list | None,
    terminal_options: Any = None,
) -> Any:
    """Produce extraction output for one or more ``--extract`` selectors.

    ``extract_specs`` is the list of raw selector strings (sections, tables,
    figures, or a single ``line:`` range). Multiple selectors are assembled in
    spec order, separated by ``---``. Returns a str (text targets) or bytes
    (binary targets). Line numbering is only meaningful for Markdown output and
    references the full Markdown render.
    """
    from all2md.ast.extraction import build_extracted_document, parse_extract_selector

    line_specs = [spec for spec in extract_specs if is_line_extract_spec(spec)]
    if line_specs:
        if len(extract_specs) > 1:
            raise ValueError("A 'line:' --extract range cannot be combined with other --extract selectors.")
        return _extract_by_lines(
            doc, extract_specs[0], render_target, line_numbers, effective_options, transforms, terminal_options
        )

    if (
        len(extract_specs) == 1
        and line_numbers
        and terminal_options is None
        and render_target == "markdown"
        and parse_extract_selector(extract_specs[0]).kind == "section"
    ):
        # Slice the original rendered lines for each selected section so the
        # reported numbers are the document's true line numbers (matching what
        # --outline -ln and full -ln report), not extract-relative ones. Only
        # plain section selectors carry meaningful per-line numbers.
        return _extract_sections_with_line_numbers(doc, extract_specs[0], effective_options)

    extracted = build_extracted_document(doc, extract_specs)
    if transforms:
        for transform in transforms:
            extracted = transform.transform(extracted)
    return _render_doc(extracted, render_target, effective_options, terminal_options)


def _parse_line_indices(spec_body: str, total_lines: int, original_spec: str) -> list[int]:
    """Parse the body of a ``line:`` spec into sorted 0-based line indices."""
    from all2md.ast.sections import parse_section_ranges

    try:
        indices = parse_section_ranges(spec_body, total_lines)
    except (ValueError, IndexError) as exc:
        raise ValueError(f"Invalid line range specification '{original_spec}': {exc}") from exc

    if not indices:
        raise ValueError(f"No lines selected by '{original_spec}' (document has {total_lines} lines)")
    return indices


def _gather_selected_lines(md_lines: list[str], indices: list[int]) -> tuple[list[str], list[int | None]]:
    """Collect selected lines and their 1-based numbers, blank-separating gaps."""
    out_lines: list[str] = []
    out_numbers: list[int | None] = []
    prev: int | None = None
    for i in indices:
        if prev is not None and i != prev + 1:
            # Non-adjacent selection: insert an unnumbered blank so re-parsing
            # keeps the two runs as separate blocks.
            out_lines.append("")
            out_numbers.append(None)
        out_lines.append(md_lines[i])
        out_numbers.append(i + 1)
        prev = i
    return out_lines, out_numbers


def _emit_line_selection(
    md_lines: list[str],
    indices: list[int],
    render_target: str,
    line_numbers: bool,
    effective_options: dict[str, Any],
    transforms: list | None,
    terminal_options: Any = None,
) -> Any:
    """Render a set of 0-based output-line indices to the requested target.

    Lines are always chosen from the Markdown rendering, so the numbers agree
    with ``--outline -ln``; any other target (the terminal included) re-parses
    the chosen Markdown and renders that.
    """
    from all2md.ast.line_map import number_text_lines

    out_lines, out_numbers = _gather_selected_lines(md_lines, indices)
    selected_text = "\n".join(out_lines)

    if render_target == "markdown" and terminal_options is None:
        if line_numbers:
            return number_text_lines(selected_text, out_numbers)
        return selected_text

    # Re-parse the selected Markdown so it can be rendered to any --to target.
    reparsed = to_ast(selected_text.encode("utf-8"), source_format=cast(DocumentFormat, "markdown"))
    if transforms:
        for transform in transforms:
            reparsed = transform.transform(reparsed)
    return _render_doc(reparsed, render_target, effective_options, terminal_options)


def _extract_by_lines(
    doc: Document,
    extract_spec: str,
    render_target: str,
    line_numbers: bool,
    effective_options: dict[str, Any],
    transforms: list | None,
    terminal_options: Any = None,
) -> Any:
    """Extract content by output line range (``line:X-Y``)."""
    rendered_markdown = _render_reference_markdown(doc, effective_options)
    md_lines = rendered_markdown.split("\n")

    spec_body = extract_spec.strip()[len(LINE_EXTRACT_PREFIX) :].strip()
    indices = _parse_line_indices(spec_body, len(md_lines), extract_spec)

    return _emit_line_selection(
        md_lines, indices, render_target, line_numbers, effective_options, transforms, terminal_options
    )


def _line_indices_for_selection(line_select: str, total_lines: int) -> list[int]:
    """Resolve a normalized ``--head``/``--tail``/``--lines`` spec to 0-based indices.

    ``line_select`` is one of ``head:N``, ``tail:N``, or ``lines:<range>`` where
    ``<range>`` uses the same 1-based, inclusive grammar as ``line:`` (e.g.
    ``10-25``, ``-25``, ``40-``).
    """
    kind, _, body = line_select.partition(":")
    body = body.strip()

    if kind == "head":
        n = max(0, int(body))
        return list(range(0, min(n, total_lines)))

    if kind == "tail":
        n = max(0, int(body))
        return list(range(max(0, total_lines - n), total_lines))

    if kind == "lines":
        indices = _parse_line_indices(body, total_lines, f"--lines {body}")
        return indices

    raise ValueError(f"Unknown line selection: {line_select}")


def _line_range_output(
    doc: Document,
    line_select: str,
    render_target: str,
    line_numbers: bool,
    effective_options: dict[str, Any],
    transforms: list | None,
    terminal_options: Any = None,
) -> Any:
    """Produce output for the ``--head``/``--tail``/``--lines`` flags."""
    rendered_markdown = _render_reference_markdown(doc, effective_options)
    md_lines = rendered_markdown.split("\n")
    indices = _line_indices_for_selection(line_select, len(md_lines))
    return _emit_line_selection(
        md_lines, indices, render_target, line_numbers, effective_options, transforms, terminal_options
    )


def _slice_hint(x: int, y: int, word_count: int) -> str:
    """Build the hint that points at the next slice."""
    if x < y:
        nxt = f"next: --slice {x + 1}/{y}"
    else:
        nxt = "last slice"
    return f"slice {x}/{y} · ~{word_count} words · {nxt}"


def _slice_footer(x: int, y: int, word_count: int) -> str:
    """Build the trailing hint that points at the next slice (Markdown comment)."""
    return f"<!-- {_slice_hint(x, y, word_count)} -->"


def _slice_output(
    doc: Document,
    slice_spec: str,
    render_target: str,
    effective_options: dict[str, Any],
    transforms: list | None,
    terminal_options: Any = None,
) -> Any:
    """Return the Xth of Y semantic slices, with a 'next slice' footer hint.

    The document is divided into Y roughly equal parts at section boundaries
    (reusing :meth:`DocumentSplitter.split_by_parts`). Markdown output gets the
    footer as a comment and terminal output as a dimmed last line; other
    text/binary targets are rendered without it.
    """
    from all2md.ast.splitting import DocumentSplitter

    x, y = parse_slice_spec(slice_spec)
    splits = DocumentSplitter.split_into_slices(doc, num_slices=y)

    if x > len(splits):
        raise ValueError(
            f"--slice {x}/{y}: document only divides into {len(splits)} slice"
            f"{'s' if len(splits) != 1 else ''} at section boundaries; pick X within 1-{len(splits)}."
        )

    chosen = splits[x - 1]
    sliced_doc = chosen.document
    if transforms:
        for transform in transforms:
            sliced_doc = transform.transform(sliced_doc)

    if terminal_options is not None or render_target == "terminal":
        # Rendered on its own so it stays last, after any footnotes.
        hint = Document(children=[Comment(content=_slice_hint(x, len(splits), chosen.word_count))])
        body = _render_doc(sliced_doc, render_target, effective_options, terminal_options)
        footer = _render_doc(hint, render_target, effective_options, terminal_options)
        return f"{body}\n\n{footer}" if footer else body

    result = from_ast(
        sliced_doc, cast(DocumentFormat, render_target), **renderer_kwargs_for(effective_options, render_target)
    )

    if render_target == "markdown" and isinstance(result, str):
        footer = _slice_footer(x, len(splits), chosen.word_count)
        result = f"{result.rstrip()}\n\n{footer}\n"

    return result


def parse_slice_spec(spec: str) -> tuple[int, int]:
    """Parse a ``--slice X/Y`` spec into 1-based ``(x, y)``.

    Raises
    ------
    ValueError
        If the spec is malformed or out of the ``1 <= x <= y`` range.

    """
    text = spec.strip()
    if "/" not in text:
        raise ValueError(f"Invalid --slice spec '{spec}': expected 'X/Y' (e.g. '2/5').")

    x_str, _, y_str = text.partition("/")
    x_str, y_str = x_str.strip(), y_str.strip()
    if not (x_str.isdigit() and y_str.isdigit()):
        raise ValueError(f"Invalid --slice spec '{spec}': X and Y must be positive integers (e.g. '2/5').")

    x, y = int(x_str), int(y_str)
    if y < 1:
        raise ValueError(f"Invalid --slice spec '{spec}': Y (number of slices) must be at least 1.")
    if not 1 <= x <= y:
        raise ValueError(f"Invalid --slice spec '{spec}': X must satisfy 1 <= X <= Y (got X={x}, Y={y}).")

    return x, y


def line_selection_from_args(args: argparse.Namespace) -> str | None:
    """Derive a normalized line-selection string from ``--head``/``--tail``/``--lines``.

    Returns ``None`` when none of the flags are set. Only one is expected to be
    set at a time (enforced by validation); if several are present, the first of
    head/tail/lines wins.
    """
    head = getattr(args, "head", None)
    if head is not None:
        return f"head:{head}"

    tail = getattr(args, "tail", None)
    if tail is not None:
        return f"tail:{tail}"

    lines = getattr(args, "lines", None)
    if lines:
        body = lines.strip()
        if ":" in body:
            start, _, end = body.partition(":")
            body = f"{start.strip()}-{end.strip()}"
        return f"lines:{body}"

    return None


def _extract_sections_with_line_numbers(
    doc: Document,
    extract_spec: str,
    effective_options: dict[str, Any],
) -> str:
    """Render a name/index extraction as numbered original Markdown lines."""
    from all2md.ast.line_map import map_sections_to_lines, number_text_lines
    from all2md.ast.sections import get_all_sections, resolve_section_indices, subsection_ranges

    rendered_markdown = _render_reference_markdown(doc, effective_options)
    md_lines = rendered_markdown.split("\n")

    all_sections = get_all_sections(doc, min_level=1, max_level=6)
    if not all_sections:
        raise ValueError("Document contains no sections (headings)")

    selected = resolve_section_indices(all_sections, extract_spec)
    line_map = map_sections_to_lines(all_sections, rendered_markdown)

    # Each selected section spans from its heading line up to the next heading
    # at its level or above, so its subsections come with it.
    spans: list[tuple[int, int]] = []
    for i, after in sorted(subsection_ranges(all_sections, selected)):
        start = line_map[i]
        if start is None:
            continue
        end = next((line_map[j] for j in range(after, len(all_sections)) if line_map[j] is not None), None)
        if end is None:
            end = len(md_lines) + 1
        spans.append((start, end))

    out_lines: list[str] = []
    out_numbers: list[int | None] = []
    prev_end: int | None = None
    for start, end in spans:
        if prev_end is not None and start != prev_end:
            out_lines.append("")
            out_numbers.append(None)
        for line_no in range(start, end):
            out_lines.append(md_lines[line_no - 1] if 1 <= line_no <= len(md_lines) else "")
            out_numbers.append(line_no)
        prev_end = end

    return number_text_lines("\n".join(out_lines), out_numbers)


def _compute_base_input_dir(items: list[CLIInputItem], preserve_structure: bool) -> Path | None:
    """Return the shared base directory for local inputs when preserving structure."""
    if not preserve_structure:
        return None

    local_dirs: list[str] = []
    for item in items:
        if not item.is_local_file():
            continue
        path = item.best_path()
        if not path:
            continue
        try:
            local_dirs.append(str(path.parent.resolve()))
        except OSError:
            local_dirs.append(str(path.parent))

    if not local_dirs:
        return None

    try:
        return Path(os.path.commonpath(local_dirs))
    except ValueError:
        return None


def _relative_parent(item: CLIInputItem, base_input_dir: Path | None) -> Path:
    """Return the relative parent path for output generation."""
    if not base_input_dir or not item.is_local_file():
        return Path()

    path = item.best_path()
    if not path:
        return Path()

    try:
        return path.parent.resolve().relative_to(base_input_dir)
    except (ValueError, OSError):
        return Path()


def _generate_output_path_for_item(
    item: CLIInputItem,
    output_dir: Path | None,
    preserve_structure: bool,
    base_input_dir: Path | None,
    target_format: str,
    index: int,
    *,
    dry_run: bool = False,
) -> Path | None:
    """Generate an output path for a CLI input item, handling remote sources."""
    if output_dir is None:
        return None

    extension = registry.get_default_extension_for_format(target_format)
    stem = item.derive_output_stem(index)
    relative_parent = _relative_parent(item, base_input_dir) if preserve_structure else Path()

    output_path = output_dir / relative_parent / f"{stem}{extension}"
    if not dry_run:
        output_path.parent.mkdir(parents=True, exist_ok=True)
    return output_path


def _options_request_save_mode(options: dict[str, Any]) -> bool:
    """Return True if any (namespaced) attachment_mode option requests ``save``."""
    return any(key.split(".")[-1] == "attachment_mode" and value == "save" for key, value in options.items())


def _near_source_attachment_options(
    options: dict[str, Any],
    output_path: Path | None,
    args: argparse.Namespace,
) -> dict[str, Any]:
    """Co-locate saved attachments next to each output file under ``--preserve-structure``.

    When ``--preserve-structure`` is active with ``--attachment-mode save`` and the user
    did not explicitly set ``--attachment-output-dir``/``--attachment-base-url``, each
    output file's attachments are written to a shared ``.attachments`` folder beside the
    rendered Markdown and referenced with relative links (``.attachments/<file>``). This
    reuses the existing ``attachment_output_dir`` (where files are written) and
    ``attachment_base_url`` (link prefix) options threaded to every parser, so no parser
    changes are required.

    Returns the original ``options`` unchanged when the behavior does not apply.
    """
    if not getattr(args, "preserve_structure", False) or output_path is None:
        return options

    provided: set[str] = getattr(args, "_provided_args", set())
    if "attachment_output_dir" in provided or "attachment_base_url" in provided:
        return options

    if not _options_request_save_mode(options):
        return options

    # Relative to CWD (mirrors the legacy "attachments" default), located in the same
    # output directory as the Markdown file. Link base is relative to that file so the
    # rendered link reads ``.attachments/<file>`` regardless of how deep the output is.
    attachments_dir = str(output_path.parent / NEAR_SOURCE_ATTACHMENT_DIRNAME)
    link_base = f"{NEAR_SOURCE_ATTACHMENT_DIRNAME}/"

    # Defaults are omitted from the options dict, so we *add* (not just override) the
    # output-dir/base-url for every format namespace that carries an attachment_mode.
    updated = dict(options)
    for key in options:
        if key.split(".")[-1] != "attachment_mode":
            continue
        prefix = f"{key[: -len('attachment_mode')]}" if "." in key else ""
        updated[f"{prefix}attachment_output_dir"] = attachments_dir
        updated[f"{prefix}attachment_base_url"] = link_base
    return updated


class TransformSpec(TypedDict):
    """Serializable specification for reconstructing a transform instance."""

    name: str
    params: dict[str, Any]


def _final_option_segment(remainder: str) -> str:
    """Return the terminal segment of a dot-delimited option path."""
    return remainder.split(".")[-1]


def _filter_options_for_formats(
    options: dict[str, Any],
    parser_format: str | None,
    renderer_format: str | None,
) -> dict[str, Any]:
    """Project a namespaced options dict onto parser/renderer kwargs.

    Parameters
    ----------
    options : dict
        Fully-qualified options dictionary (e.g., {'pdf.pages': [1]})
    parser_format : str or None
        Detected parser format. When None, format-qualified options are applied as fallback.
    renderer_format : str or None
        Target renderer format. When None, format-qualified renderer options are applied as fallback.

    Returns
    -------
    dict
        Options dictionary suitable for passing to convert()/to_markdown().

    Notes
    -----
    When format is unknown (None), format-qualified options are still applied and will be
    used if applicable to the actual parser/renderer that handles the input. This commonly
    occurs with stdin input, collation rendering, or when format detection fails.

    """
    filtered: dict[str, Any] = {}
    parser_fallback: dict[str, Any] = {}
    renderer_fallback: dict[str, Any] = {}
    # Renderer options whose name the parser also accepts (``local_files``,
    # ``network``, ``max_asset_size_bytes``): a flat keyword would reach the
    # parser, so they go to the renderer as an options object instead.
    renderer_only: dict[str, Any] = {}
    parser_names = (
        _format_option_names(registry.get_parser_options_class, (parser_format,)) if parser_format else frozenset()
    )

    # Prefixes that name a real parser/renderer. Used to gate the unknown-format
    # fallback below so that non-format config sections (e.g. [view], [serve],
    # [diff], [search]) never have their terminals injected as parser kwargs.
    known_formats = set(registry.list_formats())

    def _is_known_format_prefix(prefix: str) -> bool:
        if prefix in known_formats:
            return True
        return prefix.startswith("renderer_") and prefix[len("renderer_") :] in known_formats

    for key, value in options.items():
        if "." not in key:
            filtered[key] = value
            continue

        prefix, remainder = key.split(".", 1)
        terminal = _final_option_segment(remainder)

        if parser_format and prefix == parser_format:
            filtered[terminal] = value
            continue

        if renderer_format and prefix in (renderer_format, f"renderer_{renderer_format}"):
            if prefix.startswith("renderer_") and terminal in parser_names:
                renderer_only[terminal] = value
            else:
                filtered[terminal] = value
            continue

        # Only format-qualified options participate in the unknown-format
        # fallback; unrecognized prefixes are dropped rather than guessed at.
        if not _is_known_format_prefix(prefix):
            continue

        if not parser_format:
            parser_fallback[terminal] = value

        if not renderer_format:
            renderer_fallback[terminal] = value

    # Apply fallback options when format is unknown
    if not parser_format and parser_fallback:
        logger.debug(
            "Parser format unknown - applying %d format-qualified option(s) as fallback: %s",
            len(parser_fallback),
            ", ".join(parser_fallback.keys()),
        )
        for key, value in parser_fallback.items():
            if key not in filtered:
                filtered[key] = value

    if not renderer_format and renderer_fallback:
        logger.debug(
            "Renderer format unknown - applying %d format-qualified option(s) as fallback: %s",
            len(renderer_fallback),
            ", ".join(renderer_fallback.keys()),
        )
        for key, value in renderer_fallback.items():
            if key not in filtered:
                filtered[key] = value

    if renderer_only and renderer_format:
        from all2md.api import _create_renderer_options_from_kwargs

        renderer_options = _create_renderer_options_from_kwargs(cast(DocumentFormat, renderer_format), **renderer_only)
        if renderer_options is not None:
            filtered["renderer_options"] = renderer_options

    return filtered


def _extract_remote_input_options(options: dict[str, Any]) -> tuple[RemoteInputOptions | None, dict[str, Any]]:
    """Split remote input configuration from the general options dict."""
    remote_prefix = "remote_input."
    remote_kwargs: dict[str, Any] = {}
    remaining: dict[str, Any] = {}

    for key, value in options.items():
        if key.startswith(remote_prefix):
            field_name = key[len(remote_prefix) :]
            if field_name == "allowed_hosts" and isinstance(value, str):
                remote_kwargs[field_name] = [host.strip() for host in value.split(",") if host.strip()]
            else:
                remote_kwargs[field_name] = value
        else:
            remaining[key] = value

    remote_options = RemoteInputOptions(**remote_kwargs) if remote_kwargs else None
    return remote_options, remaining


def _detect_format_for_path(input_path: Path | None) -> str | None:
    """Best-effort format detection for an input path."""
    if input_path is None:
        return None

    try:
        detected = registry.detect_format(input_path)
    except Exception as exc:  # pragma: no cover - defensive logging
        logger.debug("Failed to detect format for %s: %s", input_path, exc)
        return None

    return cast(str | None, detected)


def prepare_options_for_execution(
    options: dict[str, Any],
    input_path: Path | None,
    parser_hint: str,
    renderer_hint: str | None = None,
) -> dict[str, Any]:
    """Prepare CLI options for API consumption based on detected formats."""
    parser_format: str | None
    if parser_hint != "auto":
        parser_format = parser_hint
    else:
        parser_format = _detect_format_for_path(input_path)

    renderer_format: str | None
    if renderer_hint and renderer_hint != "auto":
        renderer_format = renderer_hint
    else:
        renderer_format = None
    remote_options, remaining = _extract_remote_input_options(options)
    filtered = _filter_options_for_formats(remaining, parser_format, renderer_format)
    if remote_options:
        filtered["remote_input_options"] = remote_options
    return filtered


def _option_names(options_class: type | None) -> frozenset[str]:
    """Return the keyword names an options class accepts, its nested options' names included."""
    if options_class is None or not is_dataclass(options_class):
        return frozenset()
    from all2md.api import _option_type_hints

    type_hints = _option_type_hints(options_class)
    names = set()
    for option in fields(options_class):
        names.add(option.name)
        option_type = type_hints.get(option.name, option.type)
        if is_dataclass(option_type):
            names.update(nested.name for nested in fields(option_type))
    return frozenset(names)


@functools.lru_cache(maxsize=64)
def _format_option_names(getter: Any, formats: tuple[str, ...]) -> frozenset[str]:
    """Return the names the options classes of ``formats`` accept, read through ``getter``."""
    names: set[str] = set()
    for format_name in formats:
        try:
            names |= _option_names(getter(format_name))
        except All2MdError:
            continue
    return frozenset(names)


def renderer_kwargs_for(options: dict[str, Any], render_target: str) -> dict[str, Any]:
    """Keep the options the ``render_target`` renderer accepts.

    The CLI's options are one flat mapping for the parser and the renderer. The
    modes that parse to an AST and render it themselves (``--outline``,
    ``--extract``, ``--slice``, the line windows) split it, so neither step warns
    about the other's options.
    """
    names = _format_option_names(registry.get_renderer_options_class, (render_target,))
    kept = {key: value for key, value in options.items() if key in names}
    # The object _filter_options_for_formats built, when it is this renderer's.
    renderer_options = options.get("renderer_options")
    if renderer_options is not None:
        try:
            if type(renderer_options) is registry.get_renderer_options_class(render_target):
                kept["renderer_options"] = renderer_options
        except All2MdError:
            pass
    return kept


def parser_kwargs_for(options: dict[str, Any], format_arg: str, source: Any = None) -> dict[str, Any]:
    """Drop the options that only renderers accept; the parser counterpart of :func:`renderer_kwargs_for`.

    A name the parser accepts stays even when a renderer accepts it too (Markdown's
    ``flavor``), and a name nothing accepts stays so the parser still warns about
    the typo. ``source`` detects the parser format when ``format_arg`` is ``auto``;
    when it cannot, any parser's names count.
    """
    parser_format: str | None = format_arg if format_arg != "auto" else None
    if parser_format is None and isinstance(source, (str, Path)) and "://" not in str(source):
        path = Path(source)
        parser_format = _detect_format_for_path(path) if path.is_file() else None
    formats = tuple(registry.list_formats())
    parser_names = _format_option_names(
        registry.get_parser_options_class, (parser_format,) if parser_format else formats
    )
    renderer_names = _format_option_names(registry.get_renderer_options_class, formats)
    return {
        key: value
        for key, value in options.items()
        if key != "renderer_options" and (key in parser_names or key not in renderer_names)
    }


def load_converter_config_options(*, explicit_path: str | None, no_config: bool) -> dict[str, Any]:
    """Return converter options from the config file for ``view``/``serve``.

    Standalone subcommands like ``view`` and ``serve`` only convert documents;
    they don't expose the converter's per-format flags. This reuses the main
    converter's config machinery so a single config file drives ``all2md``,
    ``view``, and ``serve`` identically -- e.g. ``[pdf] detect_columns = true``
    or a top-level ``attachment_mode`` applies everywhere.

    The result is a dot-notation options dict (e.g.
    ``{"pdf.detect_columns": True, "attachment_mode": "save"}``) ready for
    :func:`prepare_options_for_execution`. The subcommand flag sections
    (``[view]``, ``[serve]``, …) and the ``[rich]`` terminal-styling table are
    stripped so they never leak in as converter options.

    Parameters
    ----------
    explicit_path : str or None
        Explicit config path (typically from a ``--config`` flag).
    no_config : bool
        If True, skip config loading and return an empty dict.

    Returns
    -------
    dict
        Flattened converter options, or an empty dict when no config applies.

    """
    if no_config:
        return {}

    env_config_path = os.environ.get("ALL2MD_CONFIG")
    try:
        config = load_config_with_priority(explicit_path=explicit_path, env_var_path=env_config_path)
    except argparse.ArgumentTypeError as e:
        # Surface the problem but don't crash the subcommand over a bad config file.
        print(f"Warning: could not load configuration: {e}", file=sys.stderr)
        return {}

    if not isinstance(config, dict) or not config:
        return {}

    not_converter_sections = {*SUBCOMMAND_CONFIG_SECTIONS, *RETIRED_CONFIG_SECTIONS, "rich"}
    converter_config = {key: value for key, value in config.items() if key not in not_converter_sections}
    if not converter_config:
        return {}

    # Reuse the converter's config flattening/validation. An empty namespace means
    # no CLI args contribute; only the config tables are flattened to dot-keys.
    builder = DynamicCLIBuilder()
    empty_ns = argparse.Namespace(_provided_args=set())
    return builder.map_args_to_options(empty_ns, converter_config)


# Rich markdown element style names recognized by ``rich.markdown.Markdown``.
# Bare keys (e.g. ``h1``, ``block_quote``) in a ``[rich]`` config table are
# auto-prefixed with ``markdown.`` for convenience; full names are accepted too.
# Any other key is passed to Rich verbatim so arbitrary Rich styles still work.
_RICH_MARKDOWN_STYLE_KEYS = frozenset(
    {
        "markdown.paragraph",
        "markdown.text",
        "markdown.em",
        "markdown.emph",
        "markdown.strong",
        "markdown.code",
        "markdown.code_block",
        "markdown.block_quote",
        "markdown.list",
        "markdown.item",
        "markdown.item.bullet",
        "markdown.item.number",
        "markdown.hr",
        "markdown.h1",
        "markdown.h2",
        "markdown.h3",
        "markdown.h4",
        "markdown.h5",
        "markdown.h6",
        "markdown.h7",
        "markdown.link",
        "markdown.link_url",
        "markdown.s",
    }
)


def _build_rich_theme(styles: dict[str, Any] | None) -> Any:
    """Build a ``rich.theme.Theme`` from a ``[rich]`` config table.

    Maps user-supplied style entries (``key = "style string"``) onto Rich's
    named styles. Bare markdown element names such as ``h1`` or ``block_quote``
    are auto-prefixed with ``markdown.``; fully-qualified names (anything
    containing a dot) are passed through unchanged so arbitrary Rich styles can
    be overridden too.

    Parameters
    ----------
    styles : dict or None
        Mapping of style key to Rich style string (e.g. ``{"h1": "bold red"}``).

    Returns
    -------
    rich.theme.Theme or None
        A Theme to pass to ``Console(theme=...)``, or None when there is nothing
        valid to apply (so the caller keeps Rich's built-in defaults).

    """
    if not styles or not isinstance(styles, dict):
        return None

    try:
        from rich.errors import StyleSyntaxError
        from rich.style import Style
        from rich.theme import Theme
    except ImportError:
        return None

    resolved: dict[str, Style] = {}
    for raw_key, raw_value in styles.items():
        key = str(raw_key).strip()
        # Auto-prefix markdown element names (``h1``, ``item.bullet``); leave other keys verbatim.
        if f"markdown.{key}" in _RICH_MARKDOWN_STYLE_KEYS:
            key = f"markdown.{key}"

        if not isinstance(raw_value, str):
            logger.warning("Ignoring [rich] style '%s': value must be a style string", raw_key)
            continue

        try:
            resolved[key] = Style.parse(raw_value)
        except StyleSyntaxError as exc:
            logger.warning("Ignoring invalid [rich] style '%s = %s': %s", raw_key, raw_value, exc)

    if not resolved:
        return None

    return Theme(resolved)


def _get_rich_markdown_kwargs(args: argparse.Namespace) -> dict:
    """Build kwargs for Rich Markdown from CLI args.

    Parameters
    ----------
    args : argparse.Namespace
        Parsed command line arguments

    Returns
    -------
    dict
        Kwargs dictionary for Rich Markdown constructor

    Notes
    -----
    Supported Rich Markdown options:
    - code_theme: Pygments theme for code blocks
    - inline_code_theme: Pygments theme for inline code
    - hyperlinks: on only for --clickable-links all (rich cannot filter by scheme)
    - justify: Text justification (left, center, right, full)

    Note: line_numbers and indent_guides are not directly supported by
    Rich's Markdown class. These would require custom rendering.

    """
    kwargs = {}

    if hasattr(args, "rich_code_theme") and args.rich_code_theme:
        kwargs["code_theme"] = args.rich_code_theme

    if hasattr(args, "rich_inline_code_theme") and args.rich_inline_code_theme:
        kwargs["inline_code_theme"] = args.rich_inline_code_theme

    # rich's Markdown cannot pick links by scheme, so only "all" makes them clickable here.
    kwargs["hyperlinks"] = _clickable_links(args) == "all"

    if hasattr(args, "rich_justify") and args.rich_justify:
        kwargs["justify"] = args.rich_justify

    return kwargs


def _clickable_links(args: argparse.Namespace) -> ClickableLinks:
    """Return the ``--clickable-links`` level; the deprecated ``--no-rich-hyperlinks`` forces "none"."""
    if getattr(args, "rich_hyperlinks", True) is False:
        return "none"
    level = getattr(args, "clickable_links", None)
    if level == "web" or level == "all":
        return level
    return "none"


def _terminal_renderer_options(args: argparse.Namespace) -> Any:
    """Map the ``--rich-*`` flags and the ``[rich]`` config styles onto terminal renderer options.

    Parameters
    ----------
    args : argparse.Namespace
        Parsed command line arguments

    Returns
    -------
    TerminalRendererOptions

    """
    from all2md.options.terminal import TerminalRendererOptions

    styles = getattr(args, "_rich_theme_styles", None)
    return TerminalRendererOptions(
        code_theme=getattr(args, "rich_code_theme", None) or "monokai",
        inline_code_theme=getattr(args, "rich_inline_code_theme", None) or None,
        clickable_links=_clickable_links(args),
        math_mode="unicode" if getattr(args, "math", None) == "unicode" else "latex",
        justify=getattr(args, "rich_justify", None) or None,
        word_wrap=not getattr(args, "rich_no_word_wrap", False),
        styles=dict(styles) if isinstance(styles, dict) and styles else None,
    )


def _apply_rich_formatting(markdown_content: str, args: argparse.Namespace) -> tuple[str, bool]:
    """Apply Rich formatting to markdown content if requested.

    Parameters
    ----------
    markdown_content : str
        Plain markdown content to format
    args : argparse.Namespace
        Parsed command line arguments

    Returns
    -------
    tuple[str, bool]
        Tuple of (formatted_content, is_rich_formatted)
        Returns (plain_markdown, False) if rich is unavailable or not requested

    """
    try:
        from rich.console import Console
        from rich.markdown import Markdown

        # When --force-rich is set, stdout may be a pipe/redirect (e.g. piping to
        # a pager). Force terminal mode so the captured output keeps ANSI styling
        # instead of being stripped by Rich's non-TTY detection.
        force_terminal = True if getattr(args, "force_rich", False) else None
        theme = _build_rich_theme(getattr(args, "_rich_theme_styles", None))
        console = Console(force_terminal=force_terminal, theme=theme)
        rich_kwargs = _get_rich_markdown_kwargs(args)
        no_wrap = getattr(args, "rich_no_word_wrap", False)
        with console.capture() as capture:
            console.print(Markdown(markdown_content, **rich_kwargs), no_wrap=no_wrap)
        return capture.get(), True
    except ImportError:
        print("Warning: Rich library not installed. Install with: pip install all2md[cli_extras]", file=sys.stderr)
        return markdown_content, False


def _determine_syntax_language(target_format: str) -> str:
    """Map output format name to Pygments lexer name for syntax highlighting.

    This function provides explicit mappings for formats where the format
    name differs from the Pygments lexer name, and falls back to using
    the format name directly for other formats.

    Parameters
    ----------
    target_format : str
        The output format name (e.g., "html", "markdown", "rst")

    Returns
    -------
    str
        The Pygments lexer name for syntax highlighting with Rich

    """
    # Explicit mappings where format name != lexer name
    lookup = {
        "txt": "text",
        "sourcecode": "text",
        "json": "json",
        "yaml": "yaml",
    }

    normalized = target_format.lower()
    return lookup.get(normalized, normalized)


def _render_rich_text_output(text: str, args: argparse.Namespace, target_format: str) -> bool:
    """Attempt to render non-markdown text with Rich Syntax."""
    # Drawn for a terminal either way (highlighted, or printed as is when Rich cannot
    # highlight it), so the document's control characters go first.
    text = TERMINAL_UNSAFE_CHARACTERS.sub("", text)
    try:
        from rich.console import Console
        from rich.syntax import Syntax
    except ImportError:
        print("Warning: Rich library not installed. Install with: pip install all2md[cli_extras]", file=sys.stderr)
        print(text)
        return False

    no_wrap = getattr(args, "rich_no_word_wrap", False)
    theme = getattr(args, "rich_code_theme", "monokai") or "monokai"
    language = _determine_syntax_language(target_format)

    try:
        syntax = Syntax(text, language, theme=theme, word_wrap=not no_wrap)
    except Exception:
        # Fallback to plain printing when Rich can't determine lexer
        print(text)
        return False

    # Force terminal mode under --force-rich so ANSI survives a pipe/redirect.
    force_terminal = True if getattr(args, "force_rich", False) else None
    theme = _build_rich_theme(getattr(args, "_rich_theme_styles", None))
    console = Console(force_terminal=force_terminal, theme=theme)
    console.print(syntax, no_wrap=no_wrap)
    return True


def _running_under_wsl() -> bool:
    """Return ``True`` when running inside the Windows Subsystem for Linux."""
    if platform.system() != "Linux":
        return False
    try:
        with open("/proc/version") as f:
            return "microsoft" in f.read().lower()
    except Exception:
        return False


def _ansi_pager_hint() -> str:
    """Build a one-line hint about configuring an ANSI-capable pager.

    The default Windows pager (``more``) prints raw escape codes when handed
    Rich's ANSI-styled output. ``less -R`` renders them correctly, so point the
    user at it -- tailoring the message to whether ``less`` is already on PATH.
    """
    if shutil.which("less"):
        return "Tip: set PAGER to an ANSI-capable pager for styled paging, e.g. set PAGER=less -R"
    return (
        "Tip: install an ANSI-capable pager (e.g. 'less') and set PAGER to use it, e.g. set PAGER=less -R. "
        "On Windows, 'less' ships with Git for Windows or can be installed via 'scoop install less' / "
        "'winget install jftuga.less'."
    )


def _page_content(content: str, is_rich: bool = False) -> bool:
    """Page content using ``pydoc.pager``, honoring the ``PAGER`` env var.

    Paging is left entirely to the user's environment: ``pydoc.pager`` uses
    ``PAGER`` (or ``MANPAGER``) when set and falls back to the platform default
    (``more`` on Windows, ``less``/``more`` elsewhere). For Rich (ANSI) output
    we no longer refuse to page on Windows/WSL -- instead, when no PAGER is
    configured there, we drop a hint about pointing PAGER at an ANSI-capable
    pager such as ``less -R`` so styled output isn't mangled by ``more``.

    Parameters
    ----------
    content : str
        Content to page
    is_rich : bool
        Whether the content contains Rich formatting (ANSI codes)

    Returns
    -------
    bool
        True if paging succeeded, False if should fall back to printing

    """
    # When the user asked for Rich styling but hasn't configured a pager, the
    # platform default on Windows/WSL is ``more``, which renders ANSI escapes as
    # literal noise. Nudge them toward an ANSI-capable pager, then page anyway.
    pager_configured = bool(os.environ.get("PAGER") or os.environ.get("MANPAGER"))
    if is_rich and not pager_configured and (platform.system() == "Windows" or _running_under_wsl()):
        print(_ansi_pager_hint(), file=sys.stderr)

    # Use pydoc.pager (honors PAGER/MANPAGER, with a platform-default fallback).
    try:
        pydoc.pager(content)
        return True
    except Exception:
        return False


def build_transform_instances(parsed_args: argparse.Namespace) -> list | None:
    """Build transform instances from CLI arguments.

    Parameters
    ----------
    parsed_args : argparse.Namespace
        Parsed CLI arguments

    Returns
    -------
    Optional[list]
        List of transform instances (in order) or None if no transforms

    Raises
    ------
    argparse.ArgumentTypeError
        If transform is unknown or required parameters are missing

    """
    if not hasattr(parsed_args, "transform_specs"):
        parsed_args.transform_specs = []

    if not hasattr(parsed_args, "transforms") or not parsed_args.transforms:
        parsed_args.transform_specs = []
        return None

    transform_instances = []
    transform_specs: list[TransformSpec] = []

    for transform_name in parsed_args.transforms:
        try:
            metadata = transform_registry.get_metadata(transform_name)
        except ValueError as e:
            print(f"Error: Unknown transform '{transform_name}'", file=sys.stderr)
            print("Use 'all2md list-transforms' to see available transforms", file=sys.stderr)
            raise argparse.ArgumentTypeError(f"Unknown transform: {transform_name}") from e

        # Extract parameters from CLI args using centralized logic
        params = {}
        for param_name, param_spec in metadata.parameters.items():
            if param_spec.should_expose():
                # Get the dest name used in argparse namespace (consistent with builder)
                dest = param_spec.get_dest_name(param_name, transform_name)

                # Extract value using centralized extraction logic
                # This handles default filtering and _provided_args tracking
                value, was_provided = param_spec.extract_value(parsed_args, dest)

                if was_provided:
                    params[param_name] = value

        # Validate required parameters
        for param_name, param_spec in metadata.parameters.items():
            if param_spec.required and param_name not in params:
                print(f"Error: Transform '{transform_name}' requires parameter: {param_name}", file=sys.stderr)
                if param_spec.should_expose():
                    print(
                        f"Use {param_spec.get_cli_flag(param_name)} to specify this parameter",
                        file=sys.stderr,
                    )
                raise argparse.ArgumentTypeError(
                    f"Transform '{transform_name}' missing required parameter: {param_name}"
                )

        # Record serializable transform spec for reuse (e.g., across processes)
        transform_specs.append({"name": transform_name, "params": dict(params)})

        # Create transform instance
        try:
            transform = metadata.create_instance(**params)
            transform_instances.append(transform)
        except Exception as e:
            print(f"Error creating transform '{transform_name}': {e}", file=sys.stderr)
            raise argparse.ArgumentTypeError(f"Failed to create transform: {transform_name}") from e

    parsed_args.transform_specs = transform_specs

    return transform_instances


def _instantiate_transforms_from_specs(transform_specs: list[TransformSpec]) -> list[Any]:
    """Recreate transform instances from serialized specs.

    Parameters
    ----------
    transform_specs : list[TransformSpec]
        Serializable transform specifications containing names and parameters.

    Returns
    -------
    list[Any]
        List of transform instances instantiated from the registry.

    """
    if not transform_specs:
        return []

    instances: list[Any] = []
    for spec in transform_specs:
        name = spec["name"]
        params = spec.get("params", {})
        instances.append(transform_registry.get_transform(name, **params))

    return instances


def apply_security_preset(parsed_args: argparse.Namespace, options: dict[str, Any]) -> dict[str, Any]:
    """Apply security preset configurations to options.

    Parameters
    ----------
    parsed_args : argparse.Namespace
        Parsed command line arguments
    options : Dict[str, Any]
        Current options dictionary

    Returns
    -------
    Dict[str, Any]
        Updated options with security presets applied

    Notes
    -----
    Security presets set multiple options to secure defaults using format-qualified
    keys to prevent ambiguity and unintended side effects. Explicit CLI flags
    can still override preset values if specified.

    Format-qualified keys ensure precise targeting:
    - html.* -> HtmlOptions fields
    - html.network.* -> HtmlOptions.network (NetworkFetchOptions)
    - html.local_files.* -> HtmlOptions.local_files (LocalFileAccessOptions)
    - mhtml.local_files.* -> MhtmlOptions.local_files (LocalFileAccessOptions)
    - eml.html_network.* -> EmlOptions.html_network (NetworkFetchOptions)
    - max_attachment_size_bytes -> BaseParserOptions (top-level, no prefix)

    """
    # Track which preset is being used (highest security wins)
    preset_used = None

    if parsed_args.strict_html_sanitize:
        preset_used = "strict-html-sanitize"
        # Strict HTML sanitization preset - use format-qualified keys
        # HTML options
        options["html.strip_dangerous_elements"] = True
        options["html.network.allow_remote_fetch"] = False
        options["html.local_files.allow_local_files"] = False
        options["html.local_files.allow_cwd_files"] = False
        # MHTML options (shares local file access settings)
        options["mhtml.local_files.allow_local_files"] = False
        options["mhtml.local_files.allow_cwd_files"] = False
        # EML options (for HTML content in emails)
        options["eml.html_network.allow_remote_fetch"] = False

    if parsed_args.safe_mode:
        preset_used = "safe-mode"
        # Balanced security for untrusted input
        # HTML options
        options["html.strip_dangerous_elements"] = True
        options["html.network.allow_remote_fetch"] = True
        options["html.network.require_https"] = True
        options["html.local_files.allow_local_files"] = False
        options["html.local_files.allow_cwd_files"] = False
        # MHTML options
        options["mhtml.local_files.allow_local_files"] = False
        options["mhtml.local_files.allow_cwd_files"] = False
        # EML options
        options["eml.html_network.allow_remote_fetch"] = True
        options["eml.html_network.require_https"] = True

    if parsed_args.paranoid_mode:
        preset_used = "paranoid-mode"
        # Maximum security - most restrictive settings
        # HTML options
        options["html.strip_dangerous_elements"] = True
        options["html.network.allow_remote_fetch"] = False  # Block all remote fetches
        options["html.max_asset_size_bytes"] = 5 * 1024 * 1024  # 5MB
        options["html.local_files.allow_local_files"] = False
        options["html.local_files.allow_cwd_files"] = False
        # MHTML options
        options["mhtml.local_files.allow_local_files"] = False
        options["mhtml.local_files.allow_cwd_files"] = False
        # EML options
        options["eml.html_network.allow_remote_fetch"] = False  # Block all remote fetches
        options["eml.max_asset_size_bytes"] = 5 * 1024 * 1024  # 5MB
        # Base options (no format prefix - applies to all formats)
        options["max_asset_size_bytes"] = 5 * 1024 * 1024  # 5MB (reduced from default 20MB)

    # Show warning if preset is used
    if preset_used:
        print(f"Security preset applied: {preset_used}", file=sys.stderr)
        print("Note: Flags given on the command line override the preset's values.", file=sys.stderr)

    return options


def setup_and_validate_options(
    parsed_args: argparse.Namespace,
) -> tuple[dict[str, Any], DocumentFormat, list | None]:
    """Set up conversion options and build transforms.

    Parameters
    ----------
    parsed_args : argparse.Namespace
        Parsed command line arguments

    Returns
    -------
    Tuple[Dict[str, Any], DocumentFormat, Optional[list]]
        Tuple of (options_dict, format_arg, transforms)

    Raises
    ------
    argparse.ArgumentTypeError
        If config file cannot be loaded or transform building fails

    """
    # Load configuration from file (with auto-discovery if not explicitly specified)
    config_from_file = {}

    # Check if --no-config flag is set to disable all configuration file loading
    no_config = getattr(parsed_args, "no_config", False)

    if not no_config:
        env_config_path = os.environ.get("ALL2MD_CONFIG")

        # Priority order:
        # 1. Explicit --config flag
        # 2. ALL2MD_CONFIG environment variable
        # 3. Auto-discovered config (.all2md.toml or .all2md.json in cwd or home)
        explicit_config_path = getattr(parsed_args, "config", None)

        try:
            config_from_file = load_config_with_priority(
                explicit_path=explicit_config_path, env_var_path=env_config_path
            )
        except argparse.ArgumentTypeError as e:
            print(f"Error loading configuration file: {e}", file=sys.stderr)
            raise

    # Apply preset if specified (preset is applied to config, then CLI args override)
    if hasattr(parsed_args, "preset") and parsed_args.preset:
        try:
            config_from_file = apply_preset(parsed_args.preset, config_from_file)
        except ValueError as e:
            print(f"Error applying preset: {e}", file=sys.stderr)
            raise argparse.ArgumentTypeError(str(e)) from e

    # Extract the [rich] terminal-styling table before it reaches the option
    # mapper. It is consumed only by the CLI's Rich rendering layer (see
    # ``_build_rich_theme``); leaving it in would flatten into bogus
    # ``rich.*`` conversion option keys.
    rich_theme_styles: dict[str, Any] = {}
    if isinstance(config_from_file, dict):
        raw_rich = config_from_file.pop("rich", None)
        if isinstance(raw_rich, dict):
            rich_theme_styles = raw_rich
        elif raw_rich is not None:
            print("Warning: [rich] config section must be a table; ignoring.", file=sys.stderr)
    parsed_args._rich_theme_styles = rich_theme_styles

    # Map CLI arguments to options. A security preset sits above the config
    # file and below explicit flags, so a flag can relax or tighten one setting.
    builder = DynamicCLIBuilder()
    preset_options = apply_security_preset(parsed_args, {})
    options = builder.map_args_to_options(parsed_args, config_from_file, preset_options=preset_options)
    format_arg = cast(DocumentFormat, parsed_args.format if parsed_args.format != "auto" else "auto")

    # Build transform instances if --transform was used
    transforms = build_transform_instances(parsed_args)

    return options, format_arg, transforms


def process_multi_file(
    items: list[CLIInputItem],
    parsed_args: argparse.Namespace,
    options: dict[str, Any],
    format_arg: str,
    transforms: list | None = None,
) -> int:
    """Process multiple files with appropriate output handling.

    Parameters
    ----------
    items : List[CLIInputItem]
        List of CLI input items to process
    parsed_args : argparse.Namespace
        Parsed command line arguments
    options : Dict[str, Any]
        Conversion options
    format_arg : str
        Format specification
    transforms : list, optional
        List of transform instances to apply

    Returns
    -------
    int
        Exit code (0 for success, highest error code otherwise; see constants.py for complete list)

    """
    # Handle detect-only / dry-run at the top for clarity
    if parsed_args.detect_only:
        return process_detect_only(items, parsed_args, format_arg)

    if parsed_args.dry_run:
        return _process_dry_run_impl(
            items,
            parsed_args,
            format_arg,
            _compute_base_input_dir,
            _generate_output_path_for_item,
        )

    # If --zip is specified, skip disk writes and package directly to zip
    if parsed_args.zip:
        return _create_output_package(parsed_args, items, options, format_arg, transforms)

    # Check for merge-from-list mode (takes precedence over collate)
    if parsed_args.merge_from_list:
        return process_merge_from_list(parsed_args, options, format_arg, transforms)

    # Check for document splitting mode
    if getattr(parsed_args, "split_by", None):
        return process_files_with_splitting(items, parsed_args, options, format_arg, transforms)

    # Otherwise, process files normally to disk
    if parsed_args.collate:
        exit_code = process_files_collated(items, parsed_args, options, format_arg, transforms)
    else:
        # Use unified processing function for all modes (rich/progress/simple)
        # This consolidates process_with_rich_output, process_with_progress_bar, and process_files_simple
        exit_code = process_files_unified(items, parsed_args, options, format_arg, transforms)

    return exit_code


def _create_output_package(
    parsed_args: argparse.Namespace,
    input_items: list[CLIInputItem],
    options: dict[str, Any],
    format_arg: str,
    transforms: list | None = None,
) -> int:
    """Create output package (zip) after successful conversion.

    Converts files directly to zip archive using in-memory BytesIO buffers,
    eliminating intermediate disk I/O. Supports all output formats and processes
    files incrementally to minimize memory usage.

    Parameters
    ----------
    parsed_args : argparse.Namespace
        Parsed command line arguments
    input_items : List[CLIInputItem]
        List of input items to convert and package
    options : Dict[str, Any]
        Conversion options to pass to convert()
    format_arg : str
        Source format specification
    transforms : list, optional
        List of transform instances to apply

    Returns
    -------
    int
        Exit code (0 for success)

    """
    try:
        # Determine target format
        target_format = getattr(parsed_args, "output_format", "markdown")
        # For projecting renderer options, "auto" resolves the way the to-stdout path
        # resolves it; the extension and convert() call keep the caller's spelling.
        render_target = target_format if target_format != "auto" else "markdown"

        # Determine zip path
        if parsed_args.zip == "auto":
            # Use output_dir name if available, otherwise use generic name
            if hasattr(parsed_args, "output_dir") and parsed_args.output_dir:
                output_dir_name = Path(parsed_args.output_dir).name
                zip_path = Path(f"{output_dir_name}.zip")
            else:
                zip_path = Path("output.zip")
        else:
            zip_path = Path(parsed_args.zip)

        # Create the zip package directly from conversions
        # Pass user-specified options and transforms. The options dict is namespaced
        # (``pdf.pages``, and the subcommand sections' own settings such as
        # ``view.dark``), so it is projected per item exactly as the to-disk paths
        # project per input file -- otherwise every key is forwarded to convert()
        # verbatim and the unusable ones are reported to the user as their typos.
        created_zip = create_package_from_conversions(
            input_items=input_items,
            zip_path=zip_path,
            target_format=target_format,
            options=options,
            transforms=transforms,
            source_format=format_arg,
            option_resolver=lambda item: prepare_options_for_execution(
                options, item.best_path(), format_arg, render_target
            ),
        )

        print(f"Created package: {created_zip}", file=sys.stderr)
        return 0

    except Exception as e:
        logger.error(f"Failed to create output package: {e}")
        return EXIT_ERROR


def load_options_from_json(json_file_path: str) -> dict:
    """Load options from a JSON file.

    Parameters
    ----------
    json_file_path : str
        Path to the JSON file containing options

    Returns
    -------
    dict
        Dictionary of options loaded from the JSON file

    Raises
    ------
    argparse.ArgumentTypeError
        If the JSON file cannot be read or parsed

    """
    try:
        json_path = Path(json_file_path)
        if not json_path.exists():
            raise argparse.ArgumentTypeError(f"Options JSON file does not exist: {json_file_path}")

        with open(json_path, encoding="utf-8") as f:
            options = json.load(f)

        if not isinstance(options, dict):
            raise argparse.ArgumentTypeError(
                f"Options JSON file must contain a JSON object, got {type(options).__name__}"
            )

        return options

    except json.JSONDecodeError as e:
        raise argparse.ArgumentTypeError(f"Invalid JSON in options file {json_file_path}: {e}") from e
    except Exception as e:
        raise argparse.ArgumentTypeError(f"Error reading options file {json_file_path}: {e}") from e


def merge_exclusion_patterns_from_json(parsed_args: argparse.Namespace, json_options: dict) -> list[str] | None:
    """Merge exclusion patterns from JSON options if not specified via CLI.

    Parameters
    ----------
    parsed_args : argparse.Namespace
        Parsed command line arguments
    json_options : dict
        Options loaded from JSON file

    Returns
    -------
    Optional[List[str]]
        Updated exclusion patterns or None if no changes

    """
    if "exclude" in json_options and parsed_args.exclude is None:
        return json_options["exclude"]
    return None


def _is_stdin_path(list_path: Path | str) -> bool:
    """Check if the path represents stdin."""
    return list_path == "-" or str(list_path) == "-"


def _read_merge_list_content(list_path: Path | str) -> tuple[list[str], Path]:
    """Read merge list content from file or stdin.

    Returns tuple of (lines, base_directory).
    """
    if _is_stdin_path(list_path):
        return sys.stdin.readlines(), Path.cwd()

    list_path = Path(list_path)
    if not list_path.exists():
        raise argparse.ArgumentTypeError(f"Merge list file does not exist: {list_path}")

    with open(list_path, encoding="utf-8") as f:
        return f.readlines(), list_path.parent


def _parse_merge_entry(line: str, line_num: int, separator: str, list_dir: Path) -> tuple[Path, str | None] | None:
    """Parse a single merge list entry. Returns None for skipped lines."""
    line = line.strip()

    # Skip comments and blank lines
    if not line or line.startswith("#"):
        return None

    parts = line.split(separator, 1)
    file_path_str = parts[0].strip()

    if not file_path_str:
        return None

    # Get section title if provided
    section_title = parts[1].strip() if len(parts) > 1 and parts[1].strip() else None
    if section_title and section_title.startswith("#"):
        section_title = None

    # Resolve file path
    file_path = Path(file_path_str)
    if not file_path.is_absolute():
        file_path = list_dir / file_path

    # Validate file exists
    if not file_path.exists():
        raise argparse.ArgumentTypeError(
            f"File not found in merge list (line {line_num}): {file_path_str}\nResolved path: {file_path}"
        )

    return (file_path, section_title)


def parse_merge_list(list_path: Path | str, separator: str = "\t") -> list[tuple[Path, str | None]]:
    r"""Parse merge list file and return file paths with optional section titles.

    Parameters
    ----------
    list_path : Path or str
        Path to the list file containing documents to merge, or '-' to read from stdin
    separator : str, default '\t'
        Separator character for the list file (default: tab for TSV)

    Returns
    -------
    List[Tuple[Path, Optional[str]]]
        List of (file_path, section_title) tuples where section_title is None
        if not specified in the list file

    Raises
    ------
    argparse.ArgumentTypeError
        If the list file cannot be read or contains invalid entries

    Notes
    -----
    List file format:
    - TSV format: path[<separator>section_title]
    - Lines starting with # are comments
    - Blank lines are ignored
    - File paths are resolved relative to the list file directory (or cwd if stdin)
    - If no section title is provided, None is used
    - Use '-' as the path to read the list from stdin

    Examples
    --------
    List file content::

        # This is a comment
        chapter1.pdf	Introduction
        chapter2.pdf	Background
        chapter3.pdf

    Results in::

        [
            (Path('chapter1.pdf'), 'Introduction'),
            (Path('chapter2.pdf'), 'Background'),
            (Path('chapter3.pdf'), None)
        ]

    Reading from stdin::

        $ echo "chapter1.pdf\\tIntro" | all2md --merge-from-list - --out book.md

    """
    try:
        lines, list_dir = _read_merge_list_content(list_path)

        entries: list[tuple[Path, str | None]] = []
        for line_num, line in enumerate(lines, 1):
            entry = _parse_merge_entry(line, line_num, separator, list_dir)
            if entry:
                entries.append(entry)

        if not entries:
            source_desc = "stdin" if _is_stdin_path(list_path) else str(list_path)
            raise argparse.ArgumentTypeError(f"Merge list is empty or contains no valid entries: {source_desc}")

        return entries

    except argparse.ArgumentTypeError:
        raise
    except Exception as e:
        source_desc = "stdin" if _is_stdin_path(list_path) else str(list_path)
        raise argparse.ArgumentTypeError(f"Error reading merge list from {source_desc}: {e}") from e


def _merge_single_entry(
    file_path: Path,
    section_title: str | None,
    options: dict[str, Any],
    format_arg: str,
    no_section_titles: bool,
    progress_cb: Any | None = None,
) -> tuple[list, int, str | None]:
    """Process a single file for merging.

    Parameters
    ----------
    file_path : Path
        Path to file to process
    section_title : Optional[str]
        Optional section title
    options : Dict[str, Any]
        Conversion options
    format_arg : str
        Format specification
    no_section_titles : bool
        Whether to skip section titles
    progress_cb : ProgressCallback, optional
        Optional progress callback

    Returns
    -------
    tuple[list, int, Optional[str]]
        Tuple of (children nodes, exit code, error message)

    """
    try:
        # Convert file to AST
        effective_options = prepare_options_for_execution(
            options,
            file_path,
            format_arg,
        )

        doc = to_ast(
            file_path,
            source_format=cast(DocumentFormat, format_arg),
            progress_callback=progress_cb,
            **parser_kwargs_for(effective_options, format_arg, file_path),
        )

        children: list[Node] = []
        # Add section title if provided and not disabled
        if section_title and not no_section_titles:
            section_heading = Heading(level=1, content=[Text(content=section_title)])
            children.append(section_heading)

        # Add all children from this document
        children.extend(doc.children)

        return children, EXIT_SUCCESS, None

    except Exception as e:
        exit_code = get_exit_code_for_exception(e)
        error_msg = str(e)
        if isinstance(e, ImportError):
            error_msg = f"Missing dependency: {e}"
        elif not isinstance(e, All2MdError):
            error_msg = f"Unexpected error: {e}"

        return [], exit_code, error_msg


def _apply_document_transforms(merged_doc: Document, args: argparse.Namespace, transforms: list | None) -> Document:
    """Apply TOC generation and additional transforms to merged document.

    Parameters
    ----------
    merged_doc : Document
        Merged document to transform
    args : argparse.Namespace
        Command-line arguments
    transforms : list, optional
        List of transform instances

    Returns
    -------
    Document
        Transformed document

    """
    # Apply TOC generation if requested
    if args.generate_toc:
        # First, add heading IDs if they don't exist
        id_transform = AddHeadingIdsTransform()
        transformed = id_transform.transform(merged_doc)
        assert isinstance(transformed, Document), "Transform should return Document"
        merged_doc = transformed

        # Then generate TOC
        toc_transform = GenerateTocTransform(
            title=args.toc_title if hasattr(args, "toc_title") else "Table of Contents",
            max_depth=args.toc_depth if hasattr(args, "toc_depth") else 3,
            position=args.toc_position if hasattr(args, "toc_position") else "top",
        )
        transformed = toc_transform.transform(merged_doc)
        assert isinstance(transformed, Document), "Transform should return Document"
        merged_doc = transformed

    # Apply any additional transforms
    if transforms:
        for transform in transforms:
            transformed = transform.transform(merged_doc)
            assert isinstance(transformed, Document), "Transform should return Document"
            merged_doc = transformed

    return merged_doc


def _determine_output_format(args: argparse.Namespace, output_path: Path | None) -> str:
    """Determine target output format from args and output path.

    Parameters
    ----------
    args : argparse.Namespace
        Command-line arguments
    output_path : Optional[Path]
        Output path if specified

    Returns
    -------
    str
        Target format string

    """
    # Check if output_format was explicitly provided by user
    provided_args: set[str] = getattr(args, "_provided_args", set())
    if "output_format" in provided_args:
        return args.output_format

    # Auto-detect from output path
    if output_path:
        try:
            detected_target = registry.detect_format(output_path)
            # "plaintext" is ``detect_format``'s no-match fallback, so it means the
            # extension carried no target format -- fall back to markdown rather
            # than rendering through the plaintext renderer. ``--output-format
            # plaintext`` is handled above and still wins.
            return detected_target if detected_target != "plaintext" else "markdown"
        except Exception:
            return "markdown"

    return "markdown"


def warn_if_docx_template_unused(args: argparse.Namespace) -> None:
    """Tell the user a typed --template-docx does nothing because the output is not Word.

    Only a flag typed on the command line counts: a template in a config file is a standing
    setting, so it must not produce a warning on every conversion to another format.

    Parameters
    ----------
    args : argparse.Namespace
        Command-line arguments

    """
    if "renderer_docx.template_path" not in getattr(args, "_provided_args", set()):
        return
    target_format = _determine_output_format(args, Path(args.out) if args.out else None)
    if target_format != "docx":
        print(
            f"Warning: --template-docx only applies to Word output, and this conversion writes {target_format}. "
            "To write Word, add --out with a .docx file name.",
            file=sys.stderr,
        )


def warn_if_images_dropped(args: argparse.Namespace, count: int) -> None:
    """Tell the user how many images the default attachment mode left out.

    Images are off by default, so a document's pictures can vanish without the user having
    chosen that. A typed ``--attachment-mode`` (or a format's own) is a choice, so it never warns.

    Parameters
    ----------
    args : argparse.Namespace
        Command-line arguments
    count : int
        Images dropped during the conversion

    """
    if count <= 0:
        return
    provided: set[str] = getattr(args, "_provided_args", set())
    if any(name == "attachment_mode" or name.endswith(".attachment_mode") for name in provided):
        return
    noun = "image was" if count == 1 else "images were"
    print(f"Warning: {count} {noun} dropped, use `--attachment-mode base64` to include.", file=sys.stderr)


def _write_merged_output(
    merged_doc: Document,
    target_format: str,
    output_path: Path | None,
    options: dict[str, Any],
    format_arg: str,
) -> Any | None:
    """Render and write merged document to output.

    Parameters
    ----------
    merged_doc : Document
        Merged document to render
    target_format : str
        Target format for rendering
    output_path : Optional[Path]
        Output path if specified
    options : Dict[str, Any]
        Conversion options
    format_arg : str
        Format specification

    Returns
    -------
    Optional[Any]
        Rendered result if output to stdout, None if written to file

    """
    # Prepare renderer options
    render_options = renderer_kwargs_for(
        prepare_options_for_execution(options, None, format_arg, target_format), target_format
    )

    # Render the merged document
    result = from_ast(
        merged_doc,
        target_format=cast(DocumentFormat, target_format),
        output=output_path,
        transforms=None,
        **render_options,
    )

    # Handle output to stdout
    if result is not None and output_path is None:
        if isinstance(result, bytes):
            sys.stdout.buffer.write(result)
            sys.stdout.buffer.flush()
        else:
            print(terminal_safe(result))
    elif output_path is None and result is None:
        print("", end="")

    return result


def process_merge_from_list(
    args: argparse.Namespace, options: dict[str, Any], format_arg: str, transforms: list | None = None
) -> int:
    """Process files from a list file and merge them into a single document.

    Parameters
    ----------
    args : argparse.Namespace
        Command-line arguments containing merge-from-list settings
    options : Dict[str, Any]
        Conversion options
    format_arg : str
        Format specification
    transforms : list, optional
        List of transform instances to apply

    Returns
    -------
    int
        Exit code (0 for success, highest error code otherwise)

    """
    # Parse the list file
    try:
        list_path_arg = args.merge_from_list
        separator = args.list_separator if hasattr(args, "list_separator") else "\t"
        entries = parse_merge_list(list_path_arg, separator=separator)
    except Exception as e:
        print(f"Error parsing merge list: {e}", file=sys.stderr)
        return EXIT_INPUT_ERROR

    # Process entries with progress tracking
    merged_children: list = []
    failed: list = []
    max_exit_code = EXIT_SUCCESS

    show_progress = args.progress or args.rich or len(entries) > 1
    use_rich = args.rich

    with ProgressContext(use_rich, show_progress, len(entries), "Merging files from list") as progress:
        progress_callback = create_progress_context_callback(progress) if show_progress else None

        for file_path, section_title in entries:
            progress.set_postfix(f"Processing {file_path.name}")

            children, exit_code, error_msg = _merge_single_entry(
                file_path, section_title, options, format_arg, args.no_section_titles, progress_callback
            )

            if exit_code == EXIT_SUCCESS:
                merged_children.extend(children)
                progress.log(f"[OK] Processed {file_path}", level="success")
            else:
                failed.append((file_path, error_msg))
                max_exit_code = max(max_exit_code, exit_code)
                progress.log(f"[ERROR] {file_path}: {error_msg}", level="error")
                if not args.skip_errors:
                    break

            progress.update()

    # Check if any files were successfully processed
    if not merged_children:
        print("Error: No files were successfully processed", file=sys.stderr)
        return max_exit_code or EXIT_INPUT_ERROR

    # Create and transform merged document
    merged_doc = Document(children=merged_children)
    merged_doc = _apply_document_transforms(merged_doc, args, transforms)

    # Determine output path and format
    output_path: Path | None = None
    if args.out:
        output_path = Path(args.out)
        output_path.parent.mkdir(parents=True, exist_ok=True)

    target_format = _determine_output_format(args, output_path)

    # Render and write output
    try:
        _write_merged_output(merged_doc, target_format, output_path, options, format_arg)

        # Print success message
        quiet = getattr(args, "quiet", False)
        if output_path and not quiet:
            print(f"Successfully merged {len(entries)} files to {output_path}")

        # Print warnings for failed files
        if failed and not quiet:
            print(f"\nWarning: {len(failed)} file(s) failed to process:", file=sys.stderr)
            for file_path, error in failed:
                print(f"  {file_path}: {error}", file=sys.stderr)

        return max_exit_code

    except Exception as e:
        print(f"Error rendering merged document: {e}", file=sys.stderr)
        return get_exit_code_for_exception(e)


# Detection and dry-run functions moved to _processors_detect.py
# Keep public wrappers here for backward compatibility


def process_dry_run(items: list[CLIInputItem], args: argparse.Namespace, format_arg: str) -> int:
    """Show what would be processed without performing any conversions.

    This is a backward-compatible wrapper that delegates to the implementation
    in _processors_detect.py.
    """
    return _process_dry_run_impl(
        items,
        args,
        format_arg,
        _compute_base_input_dir,
        _generate_output_path_for_item,
    )


def _convert_item_to_ast_for_collation(
    item: CLIInputItem,
    options: dict[str, Any],
    format_arg: str,
    progress_callback: Any | None = None,
) -> tuple[int, ASTDocument | None, str | None]:
    """Load an input item into an AST for collation.

    Parameters
    ----------
    item : CLIInputItem
        CLI input item to convert
    options : Dict[str, Any]
        Conversion options
    format_arg : str
        Format specification
    progress_callback : ProgressCallback, optional
        Optional callback for progress updates

    Returns
    -------
    Tuple[int, Optional[ASTDocument], Optional[str]]
        Tuple of (exit_code, ast_document, error_message)

    """
    try:
        detection_hint = item.best_path()
        effective_options = prepare_options_for_execution(
            options,
            detection_hint,
            format_arg,
            renderer_hint=None,
        )

        ast_document = to_ast(
            item.raw_input,
            source_format=cast(DocumentFormat, format_arg),
            progress_callback=progress_callback,
            **parser_kwargs_for(effective_options, format_arg, detection_hint),
        )

        return EXIT_SUCCESS, ast_document, None

    except Exception as exc:
        exit_code = get_exit_code_for_exception(exc)
        error_msg = str(exc)
        if isinstance(exc, ImportError):
            error_msg = f"Missing dependency: {exc}"
        elif not isinstance(exc, All2MdError):
            error_msg = f"Unexpected error: {exc}"
        return exit_code, None, error_msg


def _collect_documents_for_collation(
    items: list[CLIInputItem],
    args: argparse.Namespace,
    options: dict[str, Any],
    format_arg: str,
) -> tuple[list[ASTDocument], list[tuple[CLIInputItem, str, int]]]:
    """Collect and convert documents for collation.

    Returns
    -------
    Tuple containing:
        - List of collected documents with heading prefixes
        - List of failures (item, error, exit_code)

    """
    collected_documents: list[ASTDocument] = []
    failures: list[tuple[CLIInputItem, str, int]] = []

    use_rich = args.rich
    show_progress = args.progress or args.rich or len(items) > 1

    with ProgressContext(use_rich, show_progress, len(items), "Loading documents") as progress:
        progress_callback = create_progress_context_callback(progress) if show_progress else None

        for item in items:
            progress.set_postfix(f"Processing {item.name}")
            exit_code, document, error = _convert_item_to_ast_for_collation(
                item, options, format_arg, progress_callback
            )

            if exit_code == EXIT_SUCCESS and document:
                # For --collate, headers are off by default; use --section-titles to enable.
                # --no-section-titles always wins if both are somehow specified.
                show_titles = getattr(args, "section_titles", False) and not args.no_section_titles
                if show_titles:
                    heading = Heading(level=1, content=[Text(f"File: {item.name}")])
                    composed_children = [heading, *document.children]
                else:
                    composed_children = list(document.children)
                composed_doc = ASTDocument(children=composed_children, metadata=document.metadata)
                collected_documents.append(composed_doc)
                progress.log(f"[OK] {item.display_name}", level="success")
            else:
                message = error or "Unknown error"
                failures.append((item, message, exit_code))
                progress.log(f"[ERROR] {item.display_name}: {message}", level="error")
                if not args.skip_errors:
                    break

            progress.update()

    return collected_documents, failures


def _merge_collected_documents(
    collected_documents: list[ASTDocument],
    transforms: list | None,
) -> ASTDocument:
    """Merge collected documents into a single document with thematic breaks.

    Parameters
    ----------
    collected_documents : List[ASTDocument]
        Documents to merge
    transforms : Optional[list]
        Transforms to apply after merging

    Returns
    -------
    ASTDocument
        Merged document

    """
    merged_children: list[Any] = []
    for index, document in enumerate(collected_documents):
        merged_children.extend(document.children)
        if index != len(collected_documents) - 1:
            merged_children.append(ThematicBreak())

    merged_document = ASTDocument(children=merged_children)

    if transforms:
        for transform in transforms:
            transformed = transform.transform(merged_document)
            assert isinstance(transformed, ASTDocument), "Transform should return Document"
            merged_document = transformed

    return merged_document


def _determine_collation_target_format(args: argparse.Namespace, output_path: Path | None) -> str:
    """Determine target format for collation output.

    Returns
    -------
    str
        Target format string

    """
    return _determine_output_format(args, output_path)


def _render_collated_document(
    merged_document: ASTDocument,
    output_path: Path | None,
    target_format: str,
    options: dict[str, Any],
    format_arg: str,
    num_documents: int,
) -> int | None:
    """Render the merged document to output.

    Returns
    -------
    Optional[int]
        Exit code if rendering failed, None if successful

    """
    render_options = renderer_kwargs_for(
        prepare_options_for_execution(options, None, format_arg, target_format), target_format
    )

    try:
        result = from_ast(
            merged_document,
            target_format=cast(DocumentFormat, target_format),
            output=output_path,
            transforms=None,
            **render_options,
        )

        if result is not None and output_path is None:
            if isinstance(result, bytes):
                print(terminal_safe(result.decode("utf-8", errors="replace")))
            else:
                print(terminal_safe(result))
        elif output_path is None and result is None:
            print("", end="")

        if output_path:
            print(f"Collated {num_documents} input(s) -> {output_path}", file=sys.stderr)

        return None

    except Exception as exc:
        exit_code = get_exit_code_for_exception(exc)
        print(f"Error rendering collated document: {exc}", file=sys.stderr)
        return exit_code


def process_files_collated(
    items: list[CLIInputItem],
    args: argparse.Namespace,
    options: dict[str, Any],
    format_arg: str,
    transforms: list | None = None,
) -> int:
    """Collate multiple inputs into a single output using an AST pipeline."""
    collected_documents, failures = _collect_documents_for_collation(items, args, options, format_arg)

    if not collected_documents:
        print("Error: No inputs were successfully processed", file=sys.stderr)
        return max((code for _, _, code in failures), default=EXIT_INPUT_ERROR)

    merged_document = _merge_collected_documents(collected_documents, transforms)

    output_path: Path | None = None
    if args.out:
        output_path = Path(args.out)
        output_path.parent.mkdir(parents=True, exist_ok=True)

    target_format = _determine_collation_target_format(args, output_path)

    render_error = _render_collated_document(
        merged_document, output_path, target_format, options, format_arg, len(collected_documents)
    )
    if render_error is not None:
        return render_error

    if not args.no_summary:
        renderer = SummaryRenderer(use_rich=args.rich)
        renderer.render_conversion_summary(
            successful=len(collected_documents),
            failed=len(failures),
            total=len(items),
            title="Collation Summary",
        )

    if failures:
        return max(code for _, _, code in failures)

    return EXIT_SUCCESS


def _determine_split_base_name(item: CLIInputItem, args: argparse.Namespace) -> str:
    """Determine base name for split files.

    Parameters
    ----------
    item : CLIInputItem
        Input item being processed
    args : argparse.Namespace
        CLI arguments

    Returns
    -------
    str
        Base name to use for split files

    """
    if args.out:
        return Path(args.out).stem
    else:
        if hasattr(item, "stem") and item.stem:
            return item.stem
        elif hasattr(item, "name") and item.name:
            return Path(item.name).stem
        else:
            return "output"


def _determine_split_output_dir(args: argparse.Namespace) -> Path:
    """Determine output directory for split files.

    Parameters
    ----------
    args : argparse.Namespace
        CLI arguments

    Returns
    -------
    Path
        Directory path for split files

    """
    if args.out:
        out_path = Path(args.out)
        return out_path.parent if out_path.parent != Path(".") else Path.cwd()
    elif args.output_dir:
        return Path(args.output_dir)
    else:
        return Path.cwd()


def _generate_split_filename(
    base_name: str,
    split_result: Any,
    target_format: str,
    naming_style: str = "numeric",
    digits: int = 3,
) -> str:
    """Generate filename for a split document.

    Parameters
    ----------
    base_name : str
        Base filename (without extension)
    split_result : SplitResult
        Split result containing index and title
    target_format : str
        Target output format (determines extension)
    naming_style : str
        Naming style: 'numeric' or 'title'
    digits : int
        Number of digits for padding

    Returns
    -------
    str
        Generated filename with extension

    """
    from all2md.converter_registry import registry

    extension = registry.get_default_extension_for_format(target_format)
    index_str = str(split_result.index).zfill(digits)

    if naming_style == "title" and split_result.title:
        slug = split_result.get_filename_slug()
        if slug:
            return f"{base_name}_{index_str}_{slug}{extension}"

    return f"{base_name}_{index_str}{extension}"


def process_files_with_splitting(
    items: list[CLIInputItem],
    args: argparse.Namespace,
    options: dict[str, Any],
    format_arg: str,
    transforms: list | None = None,
) -> int:
    """Process files with document splitting into multiple output files.

    Parameters
    ----------
    items : List[CLIInputItem]
        Input items to process
    args : argparse.Namespace
        CLI arguments including split_by specification
    options : Dict[str, Any]
        Conversion options
    format_arg : str
        Source format specification
    transforms : list, optional
        AST transforms to apply

    Returns
    -------
    int
        Exit code (0 for success)

    """
    from all2md.ast.splitting import DocumentSplitter, parse_split_spec

    try:
        strategy, param = parse_split_spec(args.split_by)
    except ValueError as e:
        print(f"Error: Invalid split specification: {e}", file=sys.stderr)
        return EXIT_INPUT_ERROR

    max_exit_code = EXIT_SUCCESS

    use_rich = args.rich
    show_progress = args.progress or args.rich or len(items) > 1

    for item in items:
        with ProgressContext(use_rich, show_progress, 1, f"Processing {item.name}") as progress:
            progress_callback = create_progress_context_callback(progress) if show_progress else None

            try:
                effective_options = prepare_options_for_execution(
                    options,
                    item.best_path(),
                    format_arg,
                )

                doc = to_ast(
                    item.raw_input,
                    source_format=cast(DocumentFormat, format_arg),
                    progress_callback=progress_callback,
                    **parser_kwargs_for(effective_options, format_arg, item.best_path()),
                )

                if transforms:
                    for transform in transforms:
                        transformed = transform.transform(doc)
                        assert isinstance(transformed, Document), "Transform should return Document"
                        doc = transformed

                if strategy == "heading":
                    splits = DocumentSplitter.split_by_heading_level(doc, level=param)
                elif strategy == "length":
                    splits = DocumentSplitter.split_by_word_count(doc, target_words=param)
                elif strategy == "parts":
                    splits = DocumentSplitter.split_by_parts(doc, num_parts=param)
                elif strategy == "break":
                    splits = DocumentSplitter.split_by_break(doc)
                elif strategy == "delimiter":
                    splits = DocumentSplitter.split_by_delimiter(doc, delimiter=param)
                elif strategy == "auto":
                    splits = DocumentSplitter.split_auto(doc)
                elif strategy in ("page", "chapter"):
                    print(
                        f"Warning: {strategy} splitting not yet implemented, using h1 fallback",
                        file=sys.stderr,
                    )
                    splits = DocumentSplitter.split_by_heading_level(doc, level=1)
                else:
                    print(f"Error: Unknown split strategy: {strategy}", file=sys.stderr)
                    return EXIT_INPUT_ERROR

                base_name = _determine_split_base_name(item, args)
                output_dir = _determine_split_output_dir(args)
                output_dir.mkdir(parents=True, exist_ok=True)

                target_format = getattr(args, "output_format", "markdown")
                if target_format == "auto":
                    target_format = "markdown"

                naming_style = getattr(args, "split_by_naming", "numeric")
                digits = getattr(args, "split_by_digits", 3)

                render_options = renderer_kwargs_for(
                    prepare_options_for_execution(options, None, format_arg, target_format), target_format
                )

                for split_result in splits:
                    filename = _generate_split_filename(
                        base_name,
                        split_result,
                        target_format,
                        naming_style,
                        digits,
                    )
                    output_path = output_dir / filename

                    from_ast(
                        split_result.document,
                        target_format=cast(DocumentFormat, target_format),
                        output=output_path,
                        **render_options,
                    )

                    progress.log(
                        f"Created: {output_path} ({split_result.word_count} words)",
                        level="success",
                    )

                print(
                    f"Successfully split {item.display_name} into {len(splits)} file(s) in {output_dir}",
                    file=sys.stderr,
                )

            except Exception as e:
                exit_code = get_exit_code_for_exception(e)
                print(f"Error processing {item.display_name}: {e}", file=sys.stderr)
                max_exit_code = max(max_exit_code, exit_code)
                if not args.skip_errors:
                    return exit_code

            progress.update()

    return max_exit_code


def generate_output_path(
    input_file: Path,
    output_dir: Path | None = None,
    preserve_structure: bool = False,
    base_input_dir: Path | None = None,
    dry_run: bool = False,
    target_format: str = "markdown",
) -> Path:
    """Generate output path for a converted file.

    Parameters
    ----------
    input_file : Path
        Input file path
    output_dir : Path, optional
        Output directory
    preserve_structure : bool
        Whether to preserve directory structure
    base_input_dir : Path, optional
        Base input directory for preserving structure
    dry_run : bool, default=False
        If True, don't create directories
    target_format : str, default="markdown"
        Target output format to determine file extension

    Returns
    -------
    Path
        Output file path

    """
    # Determine output file extension based on target format
    extension = registry.get_default_extension_for_format(target_format)

    # Generate output filename
    output_name = input_file.stem + extension

    if output_dir:
        if preserve_structure and base_input_dir:
            # Preserve directory structure
            relative_path = input_file.relative_to(base_input_dir)
            output_path = output_dir / relative_path.parent / output_name
        else:
            # Flat output directory
            output_path = output_dir / output_name

        # Ensure output directory exists (unless dry run)
        if not dry_run:
            output_path.parent.mkdir(parents=True, exist_ok=True)
    else:
        # Output in same directory as input
        output_path = input_file.parent / output_name

    return output_path


def _normalize_url_input(source_value: Any) -> Any:
    """Normalize URL inputs by fixing malformed protocol prefixes.

    Returns
    -------
    Any
        Normalized source value

    """
    if not isinstance(source_value, str):
        return source_value

    if source_value.startswith("https:/") and not source_value.startswith("https://"):
        return source_value.replace("https:/", "https://", 1)
    if source_value.startswith("http:/") and not source_value.startswith("http://"):
        return source_value.replace("http:/", "http://", 1)

    return source_value


def _detect_renderer_hint(target_format: str, output_path: Path | None) -> str:
    """Detect renderer hint from target format and output path.

    Returns
    -------
    str
        Detected renderer hint

    """
    if target_format != "auto" or output_path is None:
        return target_format

    try:
        detected_target = registry.detect_format(output_path)
        # "plaintext" is ``detect_format``'s no-match fallback: the output extension
        # told us nothing, so leave the hint at "auto" and let the caller apply its
        # markdown default instead of routing through the plaintext renderer.
        if detected_target and detected_target != "plaintext":
            return detected_target
    except Exception:
        # Format detection is best-effort; fall through to the caller's
        # default target on any error.
        pass

    return "auto"


def _output_result_to_stdout(result: Any) -> None:
    """Output conversion result to stdout.

    Parameters
    ----------
    result : Any
        Result from conversion (bytes, str, or None)

    """
    if isinstance(result, bytes):
        sys.stdout.buffer.write(result)
        sys.stdout.buffer.flush()
    elif isinstance(result, str):
        print(terminal_safe(result))


def _write_result_to_path(result: Any, output_path: Path) -> None:
    """Write a conversion result (str or bytes) to a file path."""
    if isinstance(result, bytes):
        output_path.write_bytes(result)
    elif isinstance(result, str):
        output_path.write_text(result, encoding="utf-8")


def _line_numbers_for_target(line_numbers: bool, render_target: str) -> bool:
    """Disable line numbering for non-Markdown targets, warning once if requested.

    Line numbers reference the Markdown rendering, so they are meaningless for
    binary or alternate text targets. Selection by ``line:`` still works there
    (it slices Markdown then re-renders); only the numbered display is dropped.
    """
    if line_numbers and render_target != "markdown":
        logger.warning(
            "--line-numbers only applies to Markdown output; ignoring it for target '%s'.",
            render_target,
        )
        return False
    return line_numbers


def _handle_outline_conversion(
    source_value: Any,
    format_arg: str,
    effective_options: dict[str, Any],
    progress_callback: Any | None,
    output_path: Path | None,
    outline_max_level: int,
    display_name: str,
    line_numbers: bool = False,
) -> tuple[int, str, str | None]:
    """Handle outline mode conversion.

    Returns
    -------
    Tuple[int, str, Optional[str]]
        (exit_code, display_name, error_message)

    """
    doc = to_ast(
        source_value,
        source_format=cast(DocumentFormat, format_arg),
        progress_callback=progress_callback,
        **parser_kwargs_for(effective_options, format_arg, source_value),
    )

    outline_text = _outline_output(doc, outline_max_level, line_numbers, effective_options)

    if output_path:
        output_path.write_text(outline_text, encoding="utf-8")
    else:
        print(outline_text)

    return EXIT_SUCCESS, display_name, None


def _handle_extraction_conversion(
    source_value: Any,
    format_arg: str,
    effective_options: dict[str, Any],
    progress_callback: Any | None,
    output_path: Path | None,
    target_format: str,
    extract_specs: list[str],
    local_transforms: list | None,
    display_name: str,
    line_numbers: bool = False,
) -> tuple[int, str, str | None]:
    """Handle extraction mode conversion.

    Returns
    -------
    Tuple[int, str, Optional[str]]
        (exit_code, display_name, error_message)

    """
    doc = to_ast(
        source_value,
        source_format=cast(DocumentFormat, format_arg),
        progress_callback=progress_callback,
        **parser_kwargs_for(effective_options, format_arg, source_value),
    )

    render_target = target_format if target_format != "auto" else "markdown"
    line_numbers = _line_numbers_for_target(line_numbers, render_target)
    result = _extraction_output(doc, extract_specs, render_target, line_numbers, effective_options, local_transforms)

    if output_path is not None:
        _write_result_to_path(result, output_path)
    else:
        _output_result_to_stdout(result)

    return EXIT_SUCCESS, display_name, None


def _handle_slice_conversion(
    source_value: Any,
    format_arg: str,
    effective_options: dict[str, Any],
    progress_callback: Any | None,
    output_path: Path | None,
    target_format: str,
    slice_spec: str,
    local_transforms: list | None,
    display_name: str,
) -> tuple[int, str, str | None]:
    """Handle ``--slice X/Y`` mode conversion."""
    doc = to_ast(
        source_value,
        source_format=cast(DocumentFormat, format_arg),
        progress_callback=progress_callback,
        **parser_kwargs_for(effective_options, format_arg, source_value),
    )

    render_target = target_format if target_format != "auto" else "markdown"
    result = _slice_output(doc, slice_spec, render_target, effective_options, local_transforms)

    if output_path is not None:
        _write_result_to_path(result, output_path)
    else:
        _output_result_to_stdout(result)

    return EXIT_SUCCESS, display_name, None


def _handle_line_range_conversion(
    source_value: Any,
    format_arg: str,
    effective_options: dict[str, Any],
    progress_callback: Any | None,
    output_path: Path | None,
    target_format: str,
    line_select: str,
    local_transforms: list | None,
    display_name: str,
    line_numbers: bool = False,
) -> tuple[int, str, str | None]:
    """Handle ``--head``/``--tail``/``--lines`` mode conversion."""
    doc = to_ast(
        source_value,
        source_format=cast(DocumentFormat, format_arg),
        progress_callback=progress_callback,
        **parser_kwargs_for(effective_options, format_arg, source_value),
    )

    render_target = target_format if target_format != "auto" else "markdown"
    line_numbers = _line_numbers_for_target(line_numbers, render_target)
    result = _line_range_output(doc, line_select, render_target, line_numbers, effective_options, local_transforms)

    if output_path is not None:
        _write_result_to_path(result, output_path)
    else:
        _output_result_to_stdout(result)

    return EXIT_SUCCESS, display_name, None


def _handle_normal_conversion(
    source_value: Any,
    format_arg: str,
    effective_options: dict[str, Any],
    progress_callback: Any | None,
    output_path: Path | None,
    target_format: str,
    local_transforms: list | None,
    display_name: str,
    line_numbers: bool = False,
) -> tuple[int, str, str | None]:
    """Handle normal conversion path.

    Returns
    -------
    Tuple[int, str, Optional[str]]
        (exit_code, display_name, error_message)

    """
    render_target = target_format if target_format != "auto" else "markdown"

    if _line_numbers_for_target(line_numbers, render_target):
        # Number every line of the Markdown rendering (cat -n style) so callers
        # can pick a range to feed back into --extract line:X-Y.
        from all2md.ast.line_map import number_text_lines

        markdown_content = to_markdown(
            source_value,
            source_format=cast(DocumentFormat, format_arg),
            transforms=local_transforms,
            progress_callback=progress_callback,
            **effective_options,
        )
        numbered = number_text_lines(markdown_content)
        if output_path is not None:
            output_path.write_text(numbered, encoding="utf-8")
        else:
            print(terminal_safe(numbered))
        return EXIT_SUCCESS, display_name, None

    result = convert(
        source_value,
        output=output_path,
        source_format=cast(DocumentFormat, format_arg),
        target_format=cast(DocumentFormat, render_target),
        transforms=local_transforms,
        progress_callback=progress_callback,
        **effective_options,
    )

    if output_path is None:
        _output_result_to_stdout(result)

    return EXIT_SUCCESS, display_name, None


def convert_single_file(
    input_item: CLIInputItem,
    output_path: Path | None,
    options: dict[str, Any],
    format_arg: str,
    transforms: list | None = None,
    show_progress: bool = False,
    target_format: str = "markdown",
    transform_specs: list[TransformSpec] | None = None,
    progress_callback: Any | None = None,
    extract_specs: list[str] | None = None,
    outline: bool = False,
    outline_max_level: int = 6,
    line_numbers: bool = False,
    slice_spec: str | None = None,
    line_select: str | None = None,
) -> tuple[int, str, str | None]:
    """Convert a single file to the specified target format.

    Parameters
    ----------
    input_item : CLIInputItem
        CLI input item describing the source
    output_path : Path, optional
        Output file path. If None, prints to stdout (markdown only)
    options : Dict[str, Any]
        Conversion options
    format_arg : str
        Source format specification
    transforms : list, optional
        List of transform instances to apply
    show_progress : bool, default False
        Whether to show progress (currently unused)
    target_format : str, default 'markdown'
        Target output format (e.g., 'markdown', 'docx', 'pdf', 'html')
    transform_specs : list[TransformSpec], optional
        Serializable transform specifications to rebuild in worker processes
    progress_callback : ProgressCallback, optional
        Optional callback for progress updates
    extract_specs : list[str], optional
        One or more extraction selectors (e.g., ["Introduction", "table:1"]).
        See :func:`_extraction_output` for the supported grammar.
    outline : bool, default False
        Whether to output document outline instead of full content
    outline_max_level : int, default 6
        Maximum heading level to include in outline (1-6)
    line_numbers : bool, default False
        Whether to annotate Markdown output with line numbers (outline headings,
        extracted lines, or every line of a full conversion)
    slice_spec : str, optional
        ``--slice X/Y`` specification; emit the Xth of Y semantic slices.
    line_select : str, optional
        Normalized ``--head``/``--tail``/``--lines`` selection (e.g. "head:10").

    Returns
    -------
    Tuple[int, str, Optional[str]]
        (exit_code, file_path_str, error_message)

    """
    try:
        local_transforms = transforms
        if local_transforms is None and transform_specs:
            local_transforms = _instantiate_transforms_from_specs(transform_specs)

        source_value = _normalize_url_input(input_item.raw_input)
        renderer_hint = _detect_renderer_hint(target_format, output_path)

        effective_options = prepare_options_for_execution(
            options,
            input_item.best_path(),
            format_arg,
            renderer_hint,
        )

        if outline:
            return _handle_outline_conversion(
                source_value,
                format_arg,
                effective_options,
                progress_callback,
                output_path,
                outline_max_level,
                input_item.display_name,
                line_numbers,
            )

        if slice_spec:
            return _handle_slice_conversion(
                source_value,
                format_arg,
                effective_options,
                progress_callback,
                output_path,
                renderer_hint,
                slice_spec,
                local_transforms,
                input_item.display_name,
            )

        if line_select:
            return _handle_line_range_conversion(
                source_value,
                format_arg,
                effective_options,
                progress_callback,
                output_path,
                renderer_hint,
                line_select,
                local_transforms,
                input_item.display_name,
                line_numbers,
            )

        if extract_specs:
            return _handle_extraction_conversion(
                source_value,
                format_arg,
                effective_options,
                progress_callback,
                output_path,
                renderer_hint,
                extract_specs,
                local_transforms,
                input_item.display_name,
                line_numbers,
            )

        return _handle_normal_conversion(
            source_value,
            format_arg,
            effective_options,
            progress_callback,
            output_path,
            renderer_hint,
            local_transforms,
            input_item.display_name,
            line_numbers,
        )

    except Exception as exc:
        exit_code = get_exit_code_for_exception(exc)
        error_msg = str(exc)
        if isinstance(exc, ImportError):
            error_msg = f"Missing dependency: {exc}"
        elif not isinstance(exc, All2MdError):
            error_msg = f"Unexpected error: {exc}"
        return exit_code, input_item.display_name, error_msg


# Type alias for planned conversion tasks
PlannedTask = tuple[CLIInputItem, Path | None, str, int]


def _setup_rich_output(args: argparse.Namespace) -> tuple[bool, str | None]:
    """Set up rich output detection.

    Returns
    -------
    Tuple[bool, Optional[str]]
        Tuple of (should_use_rich, error_message_if_any)

    """
    try:
        return should_use_rich_output(args, True), None
    except DependencyError as exc:
        return False, str(exc)


def _determine_target_format(args: argparse.Namespace) -> str:
    """Determine the default target format from CLI args.

    Returns
    -------
    str
        Target format string ("auto" or explicit format)

    """
    provided_args: set[str] = getattr(args, "_provided_args", set())
    if "output_format" in provided_args:
        return args.output_format
    return "auto"


def _plan_conversion_tasks(
    items: list[CLIInputItem],
    args: argparse.Namespace,
    target_format_default: str,
    base_input_dir: Path | None,
) -> list[PlannedTask]:
    """Plan conversion tasks with output paths.

    Parameters
    ----------
    items : List[CLIInputItem]
        Input items to convert
    args : argparse.Namespace
        CLI arguments
    target_format_default : str
        Default target format
    base_input_dir : Optional[Path]
        Base input directory for structure preservation

    Returns
    -------
    List[PlannedTask]
        List of (item, output_path, target_format, index) tuples

    """
    planned_tasks: list[PlannedTask] = []
    output_dir = Path(args.output_dir) if args.output_dir else None

    for index, item in enumerate(items, start=1):
        output_path: Path | None = None

        if args.out and len(items) == 1:
            output_path = Path(args.out)
            output_path.parent.mkdir(parents=True, exist_ok=True)
        elif output_dir:
            output_path = _generate_output_path_for_item(
                item,
                output_dir,
                args.preserve_structure,
                base_input_dir,
                target_format_default,
                index,
            )

        planned_tasks.append((item, output_path, target_format_default, index))

    return planned_tasks


def _should_use_parallel(args: argparse.Namespace) -> bool:
    """Determine if parallel processing should be used.

    Returns
    -------
    bool
        True if parallel processing should be used

    """
    provided_args: set = getattr(args, "_provided_args", set())
    if hasattr(args, "_provided_args") and "parallel" in provided_args and args.parallel is None:
        return True
    return isinstance(args.parallel, int) and args.parallel != 1


def _log_task_result(
    progress: ProgressContext,
    item: CLIInputItem,
    output_path: Path | None,
    exit_code: int,
    error: str | None,
) -> None:
    """Log the result of a task to the progress context.

    Parameters
    ----------
    progress : ProgressContext
        Progress context for logging
    item : CLIInputItem
        The input item that was processed
    output_path : Optional[Path]
        Output path if any
    exit_code : int
        Exit code from conversion
    error : Optional[str]
        Error message if failed

    """
    if exit_code == EXIT_SUCCESS:
        message = f"[OK] {item.display_name}"
        if output_path:
            message = f"[OK] {item.display_name} -> {output_path}"
        progress.log(message, level="success")
    else:
        progress.log(f"[ERROR] {item.display_name}: {error}", level="error")


def _execute_tasks_parallel(
    planned_tasks: list[PlannedTask],
    args: argparse.Namespace,
    options: dict[str, Any],
    format_arg: str,
    transform_specs: list[TransformSpec] | None,
    use_rich: bool,
    show_progress: bool,
) -> tuple[list[tuple[CLIInputItem, Path | None]], list[tuple[CLIInputItem, str | None, int]], int]:
    """Execute conversion tasks in parallel.

    Returns
    -------
    Tuple containing:
        - List of successful results (item, output_path)
        - List of failures (item, error, exit_code)
        - Maximum exit code encountered

    """
    results: list[tuple[CLIInputItem, Path | None]] = []
    failures: list[tuple[CLIInputItem, str | None, int]] = []
    max_exit_code = EXIT_SUCCESS

    extract_specs = getattr(args, "extract", None)
    outline = getattr(args, "outline", False)
    outline_max_level = getattr(args, "outline_max_level", 6)
    line_numbers = getattr(args, "line_numbers", False)
    slice_spec = getattr(args, "slice_spec", None)
    line_select = line_selection_from_args(args)
    max_workers = args.parallel if args.parallel else os.cpu_count()

    with ProgressContext(use_rich, show_progress, len(planned_tasks), "Converting inputs") as progress:
        with ProcessPoolExecutor(max_workers=max_workers) as executor:
            futures = {
                executor.submit(
                    convert_single_file,
                    item,
                    output_path,
                    _near_source_attachment_options(options, output_path, args),
                    format_arg,
                    None,
                    False,
                    target_format,
                    transform_specs,
                    None,
                    extract_specs,
                    outline,
                    outline_max_level,
                    line_numbers,
                    slice_spec,
                    line_select,
                ): (item, output_path)
                for item, output_path, target_format, _ in planned_tasks
            }

            for future in as_completed(futures):
                item, output_path = futures[future]
                exit_code, _, error = future.result()

                _log_task_result(progress, item, output_path, exit_code, error)

                if exit_code == EXIT_SUCCESS:
                    results.append((item, output_path))
                else:
                    failures.append((item, error, exit_code))
                    max_exit_code = max(max_exit_code, exit_code)
                    if not args.skip_errors:
                        progress.update()
                        break

                progress.update()

    return results, failures, max_exit_code


def _execute_tasks_sequential(
    planned_tasks: list[PlannedTask],
    args: argparse.Namespace,
    options: dict[str, Any],
    format_arg: str,
    transforms: list | None,
    transform_specs: list[TransformSpec] | None,
    use_rich: bool,
    show_progress: bool,
) -> tuple[list[tuple[CLIInputItem, Path | None]], list[tuple[CLIInputItem, str | None, int]], int]:
    """Execute conversion tasks sequentially.

    Returns
    -------
    Tuple containing:
        - List of successful results (item, output_path)
        - List of failures (item, error, exit_code)
        - Maximum exit code encountered

    """
    results: list[tuple[CLIInputItem, Path | None]] = []
    failures: list[tuple[CLIInputItem, str | None, int]] = []
    max_exit_code = EXIT_SUCCESS

    extract_specs = getattr(args, "extract", None)
    outline = getattr(args, "outline", False)
    outline_max_level = getattr(args, "outline_max_level", 6)
    line_numbers = getattr(args, "line_numbers", False)
    slice_spec = getattr(args, "slice_spec", None)
    line_select = line_selection_from_args(args)

    with ProgressContext(use_rich, show_progress, len(planned_tasks), "Converting inputs") as progress:
        progress_callback = create_progress_context_callback(progress) if show_progress else None

        for item, output_path, target_format, _ in planned_tasks:
            progress.set_postfix(f"Processing {item.name}")

            exit_code, _, error = convert_single_file(
                item,
                output_path,
                _near_source_attachment_options(options, output_path, args),
                format_arg,
                transforms,
                False,
                target_format,
                transform_specs,
                progress_callback,
                extract_specs,
                outline,
                outline_max_level,
                line_numbers,
                slice_spec,
                line_select,
            )

            _log_task_result(progress, item, output_path, exit_code, error)

            if exit_code == EXIT_SUCCESS:
                results.append((item, output_path))
            else:
                failures.append((item, error, exit_code))
                max_exit_code = max(max_exit_code, exit_code)
                if not args.skip_errors:
                    progress.update()
                    break

            progress.update()

    return results, failures, max_exit_code


def _render_summary_if_needed(
    args: argparse.Namespace,
    items: list[CLIInputItem],
    results: list[tuple[CLIInputItem, Path | None]],
    failures: list[tuple[CLIInputItem, str | None, int]],
    use_rich: bool,
) -> None:
    """Render conversion summary if appropriate."""
    if not args.no_summary and len(items) > 1:
        renderer = SummaryRenderer(use_rich=use_rich)
        renderer.render_conversion_summary(
            successful=len(results),
            failed=len(failures),
            total=len(items),
        )


def process_files_unified(
    items: list[CLIInputItem],
    args: argparse.Namespace,
    options: dict[str, Any],
    format_arg: str,
    transforms: list | None = None,
) -> int:
    """Process CLI inputs with unified progress handling."""
    base_input_dir = _compute_base_input_dir(items, args.preserve_structure)
    should_use_rich, rich_error = _setup_rich_output(args)

    if rich_error:
        print(f"Warning: {rich_error}", file=sys.stderr)

    target_format_default = _determine_target_format(args)

    # Special case: single item to stdout
    if len(items) == 1 and not args.out and not args.output_dir:
        return _render_single_item_to_stdout(
            items[0],
            args,
            options,
            format_arg,
            transforms,
            should_use_rich,
            target_format_default,
        )

    transform_specs = cast(list[TransformSpec] | None, getattr(args, "transform_specs", None))
    planned_tasks = _plan_conversion_tasks(items, args, target_format_default, base_input_dir)
    show_progress = args.progress or (should_use_rich and args.rich) or len(items) > 1

    if _should_use_parallel(args):
        results, failures, max_exit_code = _execute_tasks_parallel(
            planned_tasks, args, options, format_arg, transform_specs, should_use_rich, show_progress
        )
    else:
        results, failures, max_exit_code = _execute_tasks_sequential(
            planned_tasks, args, options, format_arg, transforms, transform_specs, should_use_rich, show_progress
        )

    _render_summary_if_needed(args, items, results, failures, should_use_rich)

    return max_exit_code if failures else EXIT_SUCCESS


def terminal_safe(text: str, paging: bool = False) -> str:
    """Remove the control characters a terminal would act on, when the text goes to one.

    A converted document is untrusted input: printed to a terminal, an ESC in it is
    executed rather than shown. Text bound for a terminal (stdout is a TTY, or the
    pager) loses every character in ``TERMINAL_UNSAFE_CHARACTERS``; text bound for a
    file or a pipe is returned exactly as converted. Styled output from the terminal
    renderer is cleaned in the renderer and must not pass through here, since its own
    escape sequences would be removed too.

    Parameters
    ----------
    text : str
        Unstyled document text about to be written.
    paging : bool, default False
        The text goes to the pager, which shows it in the terminal.

    Returns
    -------
    str

    """
    is_terminal = getattr(sys.stdout, "isatty", None)
    if paging or (is_terminal is not None and is_terminal()):
        return TERMINAL_UNSAFE_CHARACTERS.sub("", text)
    return text


def _output_text_with_options(content: str, args: argparse.Namespace, is_rich: bool) -> None:
    """Output text content respecting pager settings."""
    if not is_rich:
        content = terminal_safe(content, paging=bool(args.pager))
    if args.pager:
        if not _page_content(content, is_rich=is_rich):
            print(content)
    else:
        print(content)


def _apply_formatting_and_output(content: str, args: argparse.Namespace, should_use_rich: bool) -> None:
    """Apply rich formatting if enabled and output content."""
    if should_use_rich:
        formatted, is_rich = _apply_rich_formatting(content, args)
    else:
        formatted, is_rich = content, False
    _output_text_with_options(formatted, args, is_rich)


def _output_terminal_text(rendered: Any, args: argparse.Namespace) -> int:
    """Write terminal-renderer output (ANSI text) to stdout, through the pager if asked."""
    assert isinstance(rendered, str), "Terminal renderer should return str"
    _output_text_with_options(rendered, args, is_rich=True)
    return EXIT_SUCCESS


def _render_outline_mode(
    item: CLIInputItem,
    args: argparse.Namespace,
    effective_options: dict[str, Any],
    format_arg: str,
    should_use_rich: bool,
    terminal_options: Any = None,
) -> int:
    """Handle outline mode rendering."""
    outline_max_level = getattr(args, "outline_max_level", 6)
    line_numbers = getattr(args, "line_numbers", False)
    doc = to_ast(
        item.raw_input,
        source_format=cast(DocumentFormat, format_arg),
        **parser_kwargs_for(effective_options, format_arg, item.best_path()),
    )
    if terminal_options is not None:
        outline = _outline_document(doc, outline_max_level)
        return _output_terminal_text(_render_doc(outline, "markdown", {}, terminal_options), args)
    outline_text = _outline_output(doc, outline_max_level, line_numbers, effective_options)
    _apply_formatting_and_output(outline_text, args, should_use_rich)
    return EXIT_SUCCESS


def _convert_with_extraction(
    item: CLIInputItem,
    effective_options: dict[str, Any],
    format_arg: str,
    extract_specs: list[str],
    transforms: list | None,
    render_target: str,
    line_numbers: bool = False,
    terminal_options: Any = None,
) -> Any:
    """Convert with content extraction (sections/tables/figures or ``line:``)."""
    doc = to_ast(
        item.raw_input,
        source_format=cast(DocumentFormat, format_arg),
        **parser_kwargs_for(effective_options, format_arg, item.best_path()),
    )
    return _extraction_output(
        doc, extract_specs, render_target, line_numbers, effective_options, transforms, terminal_options
    )


def _emit_result_to_stdout(
    result: Any,
    args: argparse.Namespace,
    should_use_rich: bool,
    render_target: str,
    terminal_options: Any = None,
) -> int:
    """Emit a conversion result (str or bytes) to stdout with rich/pager handling."""
    if isinstance(result, bytes):
        sys.stdout.buffer.write(result)
        sys.stdout.buffer.flush()
        return EXIT_SUCCESS

    text_output = result if isinstance(result, str) else ""

    if terminal_options is not None or render_target == "terminal":
        return _output_terminal_text(text_output, args)

    if render_target == "markdown":
        _apply_formatting_and_output(text_output, args, should_use_rich)
        return EXIT_SUCCESS

    rendered = False
    if should_use_rich and args.rich and text_output:
        rendered = _render_rich_text_output(text_output, args, render_target)
    if not rendered:
        _output_text_with_options(text_output, args, is_rich=False)
    return EXIT_SUCCESS


def _render_slice_mode(
    item: CLIInputItem,
    args: argparse.Namespace,
    effective_options: dict[str, Any],
    format_arg: str,
    transforms: list | None,
    should_use_rich: bool,
    render_target: str,
    slice_spec: str,
    terminal_options: Any = None,
) -> int:
    """Handle ``--slice X/Y`` rendering to stdout."""
    doc = to_ast(
        item.raw_input,
        source_format=cast(DocumentFormat, format_arg),
        **parser_kwargs_for(effective_options, format_arg, item.best_path()),
    )
    result = _slice_output(doc, slice_spec, render_target, effective_options, transforms, terminal_options)
    return _emit_result_to_stdout(result, args, should_use_rich, render_target, terminal_options)


def _render_line_range_mode(
    item: CLIInputItem,
    args: argparse.Namespace,
    effective_options: dict[str, Any],
    format_arg: str,
    transforms: list | None,
    should_use_rich: bool,
    render_target: str,
    line_select: str,
    terminal_options: Any = None,
) -> int:
    """Handle ``--head``/``--tail``/``--lines`` rendering to stdout."""
    line_numbers = _line_numbers_for_target(getattr(args, "line_numbers", False), render_target)
    doc = to_ast(
        item.raw_input,
        source_format=cast(DocumentFormat, format_arg),
        **parser_kwargs_for(effective_options, format_arg, item.best_path()),
    )
    result = _line_range_output(
        doc, line_select, render_target, line_numbers, effective_options, transforms, terminal_options
    )
    return _emit_result_to_stdout(result, args, should_use_rich, render_target, terminal_options)


def _render_markdown_mode(
    item: CLIInputItem,
    args: argparse.Namespace,
    effective_options: dict[str, Any],
    format_arg: str,
    transforms: list | None,
    should_use_rich: bool,
    extract_specs: list[str] | None,
    terminal_options: Any = None,
) -> int:
    """Handle markdown format rendering."""
    line_numbers = getattr(args, "line_numbers", False)
    if terminal_options is not None:
        # Render the AST for the terminal directly; rich's own Markdown reader
        # would re-parse our Markdown text with a smaller dialect.
        if extract_specs:
            rendered = _convert_with_extraction(
                item, effective_options, format_arg, extract_specs, transforms, "markdown", False, terminal_options
            )
        else:
            doc = to_ast(
                item.raw_input,
                source_format=cast(DocumentFormat, format_arg),
                **parser_kwargs_for(effective_options, format_arg, item.best_path()),
            )
            rendered = from_ast(doc, "terminal", renderer_options=terminal_options, transforms=transforms)
        return _output_terminal_text(rendered, args)
    if extract_specs:
        markdown_content = _convert_with_extraction(
            item, effective_options, format_arg, extract_specs, transforms, "markdown", line_numbers
        )
    else:
        markdown_content = to_markdown(
            item.raw_input,
            source_format=cast(DocumentFormat, format_arg),
            transforms=transforms,
            **effective_options,
        )
        if line_numbers:
            from all2md.ast.line_map import number_text_lines

            markdown_content = number_text_lines(markdown_content)
    assert isinstance(markdown_content, str), "Markdown renderer should return str"
    _apply_formatting_and_output(markdown_content, args, should_use_rich)
    return EXIT_SUCCESS


def _render_other_format_mode(
    item: CLIInputItem,
    args: argparse.Namespace,
    effective_options: dict[str, Any],
    format_arg: str,
    transforms: list | None,
    should_use_rich: bool,
    render_target: str,
    extract_specs: list[str] | None,
) -> int:
    """Handle non-markdown format rendering."""
    # Line numbers reference the Markdown rendering, so they do not apply to
    # other targets; warn once if requested (selection by line: still works).
    _line_numbers_for_target(getattr(args, "line_numbers", False), render_target)

    if extract_specs:
        result = _convert_with_extraction(item, effective_options, format_arg, extract_specs, transforms, render_target)
    else:
        result = convert(
            item.raw_input,
            output=None,
            source_format=cast(DocumentFormat, format_arg),
            target_format=cast(DocumentFormat, render_target),
            transforms=transforms,
            **effective_options,
        )

    if isinstance(result, bytes):
        sys.stdout.buffer.write(result)
        sys.stdout.buffer.flush()
        return EXIT_SUCCESS

    text_output = result if isinstance(result, str) else ""

    if render_target == "terminal":
        # Already ANSI: highlighting it as source would print the escape codes.
        return _output_terminal_text(text_output, args)

    rendered = False
    if should_use_rich and args.rich and text_output:
        rendered = _render_rich_text_output(text_output, args, render_target)

    if not rendered:
        _output_text_with_options(text_output, args, is_rich=False)

    return EXIT_SUCCESS


def _render_single_item_to_stdout(
    item: CLIInputItem,
    args: argparse.Namespace,
    options: dict[str, Any],
    format_arg: str,
    transforms: list | None,
    should_use_rich: bool,
    target_format: str,
) -> int:
    """Render a single item to stdout, respecting pager and rich flags."""
    try:
        render_target = target_format if target_format != "auto" else "markdown"
        effective_options = prepare_options_for_execution(options, item.best_path(), format_arg, render_target)
        extract_specs = getattr(args, "extract", None)
        slice_spec = getattr(args, "slice_spec", None)
        line_select = line_selection_from_args(args)

        # --rich on a Markdown target draws with the terminal renderer. Line
        # numbers count lines of the Markdown source, so with them the source is
        # printed as it is: styling it would reflow the numbered lines.
        terminal_options = None
        if should_use_rich and render_target == "markdown":
            if getattr(args, "line_numbers", False):
                should_use_rich = False
            else:
                terminal_options = _terminal_renderer_options(args)

        # Handle outline mode
        if getattr(args, "outline", False):
            return _render_outline_mode(item, args, effective_options, format_arg, should_use_rich, terminal_options)

        # Handle single-slice paging
        if slice_spec:
            return _render_slice_mode(
                item,
                args,
                effective_options,
                format_arg,
                transforms,
                should_use_rich,
                render_target,
                slice_spec,
                terminal_options,
            )

        # Handle simple line windows (--head/--tail/--lines)
        if line_select:
            return _render_line_range_mode(
                item,
                args,
                effective_options,
                format_arg,
                transforms,
                should_use_rich,
                render_target,
                line_select,
                terminal_options,
            )

        # Handle markdown vs other formats
        if render_target == "markdown":
            return _render_markdown_mode(
                item, args, effective_options, format_arg, transforms, should_use_rich, extract_specs, terminal_options
            )
        return _render_other_format_mode(
            item, args, effective_options, format_arg, transforms, should_use_rich, render_target, extract_specs
        )
    except Exception as exc:
        exit_code = get_exit_code_for_exception(exc)
        print(f"Error: {exc}", file=sys.stderr)
        return exit_code
