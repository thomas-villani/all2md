"""Transform parameters on the command line, and heading ids that reach HTML."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from all2md import convert, from_ast, to_ast
from all2md.cli import main
from all2md.transforms import transform_registry

DOC = "# Title\n\nSee [docs](/docs/intro).\n\n## Title\n"


@pytest.fixture
def source(tmp_path: Path) -> Path:
    path = tmp_path / "doc.md"
    path.write_text(DOC, encoding="utf-8")
    return path


@pytest.mark.unit
class TestTransformParametersOnTheCommandLine:
    @pytest.mark.parametrize(
        ("argv", "expected"),
        [
            (["--transform", "heading-offset", "--heading-offset", "2"], "### Title"),
            (
                ["--transform", "link-rewriter", "--link-pattern", "^/docs/", "--link-replacement", "https://e/"],
                "[docs](https://e/intro)",
            ),
        ],
    )
    def test_parameter_applies_without_warning(
        self, source: Path, capsys: pytest.CaptureFixture[str], argv: list[str], expected: str
    ) -> None:
        assert main([str(source), "--no-config", *argv]) == 0

        captured = capsys.readouterr()
        assert expected in captured.out
        assert "Unknown argument" not in captured.err

    def test_unknown_transform_is_an_error_not_a_traceback(
        self, source: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        assert main([str(source), "--no-config", "--transform", "NoSuch"]) == 3

        err = capsys.readouterr().err
        assert "Unknown transform: NoSuch" in err
        assert "Traceback" not in err
        assert err.count("Unknown transform") == 1


@pytest.mark.unit
class TestHeadingIdsInHtml:
    def test_add_heading_ids_prefix_reaches_html(self) -> None:
        transform = transform_registry.get_transform("add-heading-ids", id_prefix="x-")
        html = from_ast(to_ast(DOC.encode(), source_format="markdown"), "html", transforms=[transform])

        assert re.findall(r"<h\d id=\"([^\"]+)\"", html) == ["x-title", "x-title-2"]

    def test_without_ids_headings_get_slugs(self) -> None:
        html = from_ast(to_ast(DOC.encode(), source_format="markdown"), "html")

        assert re.findall(r"<h\d id=\"([^\"]+)\"", html) == ["title", "title-2"]

    def test_toc_links_follow_the_ids(self) -> None:
        transform = transform_registry.get_transform("add-heading-ids", id_prefix="x-")
        html = from_ast(
            to_ast(DOC.encode(), source_format="markdown"), "html", include_toc=True, transforms=[transform]
        )

        assert 'href="#x-title"' in html

    def test_asciidoc_anchor_is_the_heading_id(self) -> None:
        html = convert(
            b"= Doc\n\n[[setup]]\n== Getting Set Up\n\nSee <<setup>>.\n",
            source_format="asciidoc",
            target_format="html",
        )

        assert '<h2 id="setup">' in html
        assert 'href="#setup"' in html
