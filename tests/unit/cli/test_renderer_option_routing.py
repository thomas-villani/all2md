"""A renderer's local_files/network options reach the renderer, not a parser with the same names."""

from __future__ import annotations

import base64
import zipfile
from pathlib import Path

import pytest

from all2md.cli import main
from all2md.cli.builder import create_parser
from all2md.cli.processors import prepare_options_for_execution, setup_and_validate_options

# A 1x1 PNG.
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)


def _media(path: Path) -> list[str]:
    with zipfile.ZipFile(path) as archive:
        return [name for name in archive.namelist() if name.startswith("word/media/")]


@pytest.fixture
def html_with_image(tmp_path: Path) -> Path:
    (tmp_path / "dot.png").write_bytes(PNG)
    source = tmp_path / "page.html"
    source.write_text('<p>Before <img src="dot.png" alt="dot"> after</p>', encoding="utf-8")
    return source


@pytest.mark.unit
class TestHtmlToDocxLocalImages:
    def test_renderer_flag_embeds_the_image(self, html_with_image: Path, tmp_path: Path) -> None:
        out = tmp_path / "out.docx"

        assert (
            main(
                [
                    str(html_with_image),
                    "--no-config",
                    "--out",
                    str(out),
                    "--docx-renderer-local-files-allow-local-files",
                ]
            )
            == 0
        )
        assert _media(out) == ["word/media/image1.png"]

    def test_without_the_flag_the_image_is_skipped(self, html_with_image: Path, tmp_path: Path) -> None:
        out = tmp_path / "out.docx"

        assert main([str(html_with_image), "--no-config", "--out", str(out)]) == 0
        assert _media(out) == []

    def test_config_section_embeds_the_image(self, html_with_image: Path, tmp_path: Path) -> None:
        config = tmp_path / "all2md.toml"
        config.write_text("[renderer_docx.local_files]\nallow_local_files = true\n", encoding="utf-8")
        out = tmp_path / "out.docx"

        assert main([str(html_with_image), "--config", str(config), "--out", str(out)]) == 0
        assert _media(out) == ["word/media/image1.png"]


@pytest.mark.unit
class TestOptionsGoToTheirOwnSide:
    @staticmethod
    def _effective(argv: list[str]) -> dict:
        options, _, _ = setup_and_validate_options(create_parser().parse_args(argv))
        return prepare_options_for_execution(options, Path(argv[0]), "auto", "docx")

    def test_renderer_flag_does_not_reach_the_parser(self) -> None:
        effective = self._effective(["page.html", "--docx-renderer-local-files-allow-local-files"])

        assert "allow_local_files" not in effective
        assert effective["renderer_options"].local_files.allow_local_files is True

    def test_parser_and_renderer_flags_both_apply(self) -> None:
        effective = self._effective(
            ["page.html", "--html-local-files-allow-local-files", "--docx-renderer-network-allow-remote-fetch"]
        )

        assert effective["allow_local_files"] is True
        assert "allow_remote_fetch" not in effective
        assert effective["renderer_options"].network.allow_remote_fetch is True
        assert effective["renderer_options"].local_files.allow_local_files is False

    def test_markdown_input_keeps_flat_options(self) -> None:
        options, _, _ = setup_and_validate_options(
            create_parser().parse_args(["notes.md", "--docx-renderer-local-files-allow-local-files"])
        )
        effective = prepare_options_for_execution(options, Path("notes.md"), "markdown", "docx")

        # The Markdown parser has no local_files, so nothing collides.
        assert effective.get("allow_local_files") is True
