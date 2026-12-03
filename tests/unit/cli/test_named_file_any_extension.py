"""A file named on the command line is converted whatever its extension."""

from __future__ import annotations

import bz2
import gzip
import lzma
from pathlib import Path

import pytest

from all2md.cli import main
from all2md.cli.commands.shared import collect_input_files


@pytest.mark.unit
class TestNamedFiles:
    @pytest.mark.parametrize(
        ("name", "compress"),
        [("data.csv.gz", gzip.compress), ("data.csv.bz2", bz2.compress), ("data.csv.xz", lzma.compress)],
    )
    def test_compressed_file_by_path(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str], name: str, compress
    ) -> None:
        source = tmp_path / name
        source.write_bytes(compress(b"a,b\n1,2\n"))

        assert main([str(source), "--no-config"]) == 0
        assert "| 1 | 2 |" in capsys.readouterr().out

    def test_extensionless_file_with_format(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        source = tmp_path / "notes"
        source.write_text("# Title\n\nSome **bold** text.\n", encoding="utf-8")

        assert main([str(source), "--no-config", "--format", "markdown"]) == 0
        assert "Some **bold** text." in capsys.readouterr().out

    def test_directory_still_filtered_by_extension(self, tmp_path: Path) -> None:
        (tmp_path / "keep.md").write_text("# Keep\n", encoding="utf-8")
        (tmp_path / "skip.gz").write_bytes(gzip.compress(b"x"))
        (tmp_path / "noext").write_text("x", encoding="utf-8")

        names = [item.display_name.rsplit("/", 1)[-1] for item in collect_input_files([str(tmp_path)])]

        assert names == ["keep.md"]

    def test_explicit_extensions_still_filter_named_files(self, tmp_path: Path) -> None:
        source = tmp_path / "data.csv.gz"
        source.write_bytes(gzip.compress(b"a,b\n"))

        assert collect_input_files([str(source)], extensions=[".md"]) == []
