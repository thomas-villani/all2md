#  Copyright (c) 2025 Tom Villani, Ph.D.
#
# src/all2md/parsers/_eml_html_thread.py
"""Split the HTML body of an email into the messages it quotes.

A plain-text body loses the nesting of a reply chain, so text that follows a
quote (a signature, the notice a mail server appends) can only be given to the
oldest message. The HTML body keeps the nesting as blockquotes.
"""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import parse_qs, urlsplit

from all2md.options.eml import EmlOptions

_BLOCK_TAGS = frozenset(
    "address article aside blockquote body center dd div dl dt fieldset figure footer form h1 h2 h3 h4 h5 h6 "
    "header hr html li main nav ol p pre section table tbody td tfoot th thead tr ul".split()
)
_WRAPPER_TAGS = frozenset(("html", "body", "div", "center", "section", "article", "main"))
_IGNORED_TAGS = frozenset(("head", "style", "script", "title", "template"))
_MAX_BOUNDARY_CHARS = 6000

# Whitespace, and the characters a client may put in an otherwise blank block.
_INVISIBLE = "".join(chr(code) for code in (0x09, 0x0A, 0x0D, 0x20, 0xA0, 0x200B, 0xFEFF))


def _text_lines(element: Any) -> list[str]:
    """Return the non-blank text lines of an element, broken at ``<br>`` and block edges."""
    from bs4.element import NavigableString, PreformattedString, Tag

    pieces: list[str] = []

    def visit(node: Any) -> None:
        if isinstance(node, PreformattedString):
            return  # comments, doctypes, Outlook's conditional sections
        if isinstance(node, NavigableString):
            pieces.append(re.sub(r"\s+", " ", str(node)))
        elif isinstance(node, Tag) and node.name not in _IGNORED_TAGS:
            if node.name == "br":
                pieces.append("\n")
                return
            block = node.name in _BLOCK_TAGS
            if block:
                pieces.append("\n")
            for child in node.children:
                visit(child)
            if block:
                pieces.append("\n")

    visit(element)
    lines = (re.sub(r"\s+", " ", line).strip() for line in "".join(pieces).split("\n"))
    return [re.sub(r"\s*<\s*([^<>\s]+)\s*>", r" <\1>", line) for line in lines if line]


def _clean_links(soup: Any, options: EmlOptions) -> None:
    """Remove the links a mail client added, and unwrap redirects, in place."""
    wrappers = tuple(options.url_wrappers or ()) if options.clean_wrapped_urls else ()
    for anchor in soup.find_all("a", href=True):
        href = anchor["href"].strip()
        try:
            parts = urlsplit(href)
            host = (parts.hostname or "").lower()
        except ValueError:
            continue
        google = re.fullmatch(r"(?:www\.)?google\.[a-z.]+", host) is not None
        wrapped = any(host == wrapper or host.endswith("." + wrapper) for wrapper in wrappers)
        text = anchor.get_text().strip()
        if (google and parts.path.startswith("/maps/") and "entry=gmail" in parts.query) or parts.scheme == "tel":
            anchor.unwrap()
        elif (google and parts.path == "/url") or wrapped:
            query = parse_qs(parts.query)
            target = next((query[key][0] for key in ("q", "url", "u") if query.get(key)), "")
            if target.lower().startswith(("http://", "https://")):
                anchor["href"] = target
            elif wrapped:
                anchor.unwrap()  # a tracking link with no readable target
        elif parts.scheme == "mailto" and parts.path.lower() == text.lower():
            anchor.unwrap()


def _tidy_markup(soup: Any) -> None:
    """Turn client layout into plain blocks, in place.

    One-column and one-row tables (Outlook's signatures and notices) become
    blocks, line breaks at the edge of a block go, and an image that points at a MIME part
    (``cid:``) becomes its alt text or file name, since nothing resolves it.
    """
    from bs4.element import NavigableString, Tag

    def has_content(element: Any) -> bool:
        return bool(element.get_text().strip(_INVISIBLE)) or element.find(["img", "hr"]) is not None

    for table in reversed(soup.find_all("table")):
        own = [node for node in table.find_all(True) if node.find_parent("table") is table]
        rows = [
            [cell for cell in row.find_all(["td", "th"], recursive=False) if has_content(cell)]
            for row in own
            if row.name == "tr"
        ]
        if len([cells for cells in rows if cells]) > 1 and any(len(cells) > 1 for cells in rows):
            continue
        for cells in rows:
            if len(cells) < 2 or any(len(_text_lines(cell)) > 1 for cell in cells):
                continue
            # One row of one-line cells is a line of text.
            for cell in cells:
                for block in cell.find_all(list(_BLOCK_TAGS - {"hr"})):
                    block.insert_after(" ")
                    block.unwrap()
                cell.name = "span"
                cell.insert_after(" ")
        for node in own:
            if node.name in ("tbody", "thead", "tfoot", "tr", "td", "th"):
                node.name = "div"
            elif node.name in ("col", "colgroup"):
                node.decompose()
        table.name = "div"
        for cell in table.find_all("div"):
            if not has_content(cell):
                cell.decompose()

    # Outlook indents an answer below a numbered point as a list holding only
    # a list, beside the point's own list; it belongs to that point.
    for outer in soup.find_all(["ol", "ul"]):
        inner = outer.find_all(True, recursive=False)
        before = outer.find_previous_sibling(True)
        if not inner or any(child.name not in ("ol", "ul") for child in inner):
            continue
        items = before.find_all("li", recursive=False) if before is not None and before.name in ("ol", "ul") else []
        if items:
            items[-1].extend([child.extract() for child in inner])
            outer.decompose()

    for image in soup.find_all("img"):
        source = str(image.get("src") or "")
        if source.lower().startswith("cid:"):
            name = str(image.get("alt") or "").strip() or source[4:].split("@", 1)[0]
            image.replace_with(NavigableString(f"[{name}]"))

    def trim(element: Any, from_end: bool) -> None:
        for child in list(reversed(element.contents) if from_end else element.contents):
            if not isinstance(child, Tag):
                text = str(child)
                if not text.strip(_INVISIBLE):
                    continue
                if type(child) is NavigableString:
                    child.replace_with(NavigableString(text.rstrip() if from_end else text.lstrip()))
                return
            if child.name == "br":
                child.extract()
                continue
            if child.name == "pre":
                return
            trim(child, from_end)
            if has_content(child) or child.name in ("img", "hr"):
                return

    for block in soup.find_all(["p", "div", "li", "blockquote"]):
        trim(block, from_end=False)
        trim(block, from_end=True)


class _ThreadSplitter:
    """Walk a message's HTML and give every block to the message that wrote it."""

    def __init__(self, options: EmlOptions) -> None:
        self.options = options
        self.messages: list[dict[str, Any]] = [{"parts": []}]
        self.current = 0
        self.pending: int | None = None  # an attribution line waiting for its quote
        self.boundaries: dict[int, tuple[str, dict[str, Any]]] = {}
        self.structural: set[int] = set()
        self.stream: list[str] = []  # squashed text of every block, in document order

    def split(self, soup: Any) -> list[dict[str, Any]]:
        """Return the messages, newest first, each with its ``parts``."""
        root = soup.body or soup
        self._find_boundaries(root)
        for quote in root.find_all("blockquote") if self.boundaries else ():
            for parent in quote.parents:
                if parent.name not in _WRAPPER_TAGS:
                    break
                self.structural.add(id(parent))
        self._walk(root, owner=0)
        self._drop_previews()
        return self.messages

    def _boundary(self, element: Any) -> tuple[str, dict[str, Any]] | None:
        from all2md.parsers.eml import _SEPARATOR_LINE_RE, _match_attribution, _match_header_block

        text = element.get_text()
        if len(text) > _MAX_BOUNDARY_CHARS or ("From" not in text and "wrote" not in text):
            return None
        lines = _text_lines(element)
        while lines and _SEPARATOR_LINE_RE.match(lines[0]):
            lines.pop(0)
        if not lines:
            return None
        header = _match_header_block(lines, 0)
        if header and header[0] == len(lines):
            return "header", header[1]
        if self.options.detect_reply_separators:
            attribution = _match_attribution(lines, 0)
            if attribution and attribution[0] == len(lines):
                return "attribution", attribution[1]
        return None

    def _find_boundaries(self, element: Any) -> None:
        from bs4.element import Tag

        for child in element.children:
            if not isinstance(child, Tag) or child.name in _IGNORED_TAGS:
                continue
            # A quote holding only its own attribution line (Apple Mail) is
            # entered, so the line is found inside it.
            found = self._boundary(child) if child.name in _BLOCK_TAGS and child.name != "blockquote" else None
            if found:
                self.boundaries[id(child)] = found
                self.structural.update(id(parent) for parent in child.parents)
            else:
                self._find_boundaries(child)

    def _walk(self, element: Any, owner: int) -> None:
        from bs4.element import PreformattedString, Tag

        inline: list[Any] = []
        for child in list(element.children):
            if isinstance(child, PreformattedString) or (isinstance(child, Tag) and child.name in _IGNORED_TAGS):
                continue
            if not isinstance(child, Tag) or (child.name not in _BLOCK_TAGS and id(child) not in self.structural):
                inline.append(child)
                continue
            self._flush(inline)
            if id(child) in self.boundaries:
                self._start_message(child)
            elif child.name == "blockquote" and (self.pending is not None or id(child) in self.structural):
                self._enter_quote(child, owner)
            elif id(child) in self.structural:
                self._walk(child, owner)
            else:
                self._emit([child])
        self._flush(inline)

    def _enter_quote(self, quote: Any, owner: int) -> None:
        outer = self.current
        if self.pending is not None:
            self.current, self.pending = self.pending, None
        self._walk(quote, owner=self.current)
        # Back outside the quote. Under an Outlook header block, a writer who
        # replied above the quote has nothing below it: what follows was added
        # by the message this level belongs to (its signature, its server's
        # notice). With no text above, what follows is the reply itself.
        self.current = owner if outer != owner and self.messages[outer]["parts"] else outer

    def _start_message(self, element: Any) -> None:
        from all2md.parsers.eml import _SEPARATOR_LINE_RE, _squash

        kind, metadata = self.boundaries[id(element)]
        self.stream.append(_squash("".join(_text_lines(element))))
        previous = self.messages[self.current]["parts"]
        while previous and (not previous[-1][1] or _SEPARATOR_LINE_RE.match(previous[-1][1])):
            if "<img" in previous[-1][0]:
                break
            previous.pop()  # the rule or separator line above a quoted message
        self.messages.append({**metadata, "parts": []})
        if kind == "header":
            self.current, self.pending = len(self.messages) - 1, None
        else:
            self.pending = len(self.messages) - 1

    def _flush(self, inline: list[Any]) -> None:
        if inline:
            self._emit(list(inline), wrap=True)
            inline.clear()

    def _emit(self, nodes: list[Any], wrap: bool = False) -> None:
        from bs4.element import Tag

        from all2md.parsers.eml import _squash

        text = " ".join(line for node in nodes for line in _text_lines(node)).strip(_INVISIBLE)
        kept = any(isinstance(n, Tag) and (n.name in ("hr", "img") or n.find(["hr", "img"])) for n in nodes)
        if not text and not kept:
            return
        if self.pending is not None and text:
            # No quote followed the attribution line: its message runs on flat.
            self.current, self.pending = self.pending, None
        html = "".join(str(n) if isinstance(n, Tag) else n.output_ready(formatter="minimal") for n in nodes)
        if wrap:
            html = f"<div>{html}</div>"
        self.messages[self.current]["parts"].append((html, text, len(self.stream)))
        self.stream.append(_squash(text))

    def _drop_previews(self) -> None:
        """Drop Gmail's hidden preview: a first block that repeats the text after it."""
        from all2md.parsers.eml import _PREVIEW_MIN_CHARS

        for message in self.messages:
            first = next((part for part in message["parts"] if part[1]), None)
            if first is None or len(self.stream[first[2]]) < _PREVIEW_MIN_CHARS:
                continue
            snippet, following = self.stream[first[2]], ""
            for text in self.stream[first[2] + 1 :]:
                following += text
                if len(following) >= len(snippet):
                    break
            if following.startswith(snippet):
                message["parts"].remove(first)


def split_html_thread(html: str, options: EmlOptions) -> list[dict[str, Any]] | None:
    """Split an HTML email body into its messages, newest first.

    Parameters
    ----------
    html : str
        The HTML body.
    options : EmlOptions
        ``detect_reply_separators`` and the link-cleaning options apply.

    Returns
    -------
    list[dict[str, Any]] | None
        The shape :func:`all2md.parsers.eml.split_chain` returns, with
        ``content_nodes`` (AST nodes) in place of text. None when
        BeautifulSoup is missing, the markup cannot be walked, or it holds
        no quoted message.

    """
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        return None
    from all2md.api import to_ast
    from all2md.parsers.eml import eml_html_options

    try:
        soup = BeautifulSoup(html.replace(chr(0x200B), "").replace(chr(0xFEFF), ""), "html.parser")
        _clean_links(soup, options)
        _tidy_markup(soup)
        messages = _ThreadSplitter(options).split(soup)
    except RecursionError:
        return None
    if len(messages) < 2:
        return None
    for message in messages:
        source = "".join(part[0] for part in message.pop("parts"))
        message["content"] = ""
        # The nodes are used as they are: going through Markdown would let
        # literal "<tag>" text in an email come back as HTML.
        message["content_nodes"] = (
            list(
                to_ast(source.encode("utf-8"), source_format="html", parser_options=eml_html_options(options)).children
            )
            if source
            else []
        )
    return messages
