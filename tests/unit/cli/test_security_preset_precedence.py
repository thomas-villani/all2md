"""A security preset sits above the config file and below explicit flags."""

from __future__ import annotations

from pathlib import Path

import pytest

from all2md.cli.builder import create_parser
from all2md.cli.processors import setup_and_validate_options

FIVE_MB = 5 * 1024 * 1024


def _options(argv: list[str]) -> dict:
    options, _, _ = setup_and_validate_options(create_parser().parse_args(argv))
    return options


@pytest.mark.unit
class TestPresetPrecedence:
    def test_preset_alone(self) -> None:
        options = _options(["page.html", "--paranoid-mode"])

        assert options["html.max_asset_size_bytes"] == FIVE_MB
        assert options["html.network.allow_remote_fetch"] is False

    @pytest.mark.parametrize(
        "argv",
        [
            ["page.html", "--paranoid-mode", "--html-max-asset-size-bytes", "10485760"],
            ["page.html", "--html-max-asset-size-bytes", "10485760", "--paranoid-mode"],
        ],
    )
    def test_explicit_flag_wins_in_either_order(self, argv: list[str]) -> None:
        options = _options(argv)

        assert options["html.max_asset_size_bytes"] == 10485760
        # The flag changes one setting; the rest of the preset stays.
        assert options["html.network.allow_remote_fetch"] is False
        assert options["html.strip_dangerous_elements"] is True

    def test_explicit_boolean_flag_wins(self) -> None:
        options = _options(["page.html", "--paranoid-mode", "--html-network-allow-remote-fetch"])

        assert options["html.network.allow_remote_fetch"] is True

    def test_global_flag_wins(self) -> None:
        options = _options(["page.html", "--paranoid-mode", "--max-asset-size-bytes", "1000"])

        assert options["html.max_asset_size_bytes"] == 1000
        assert options["eml.max_asset_size_bytes"] == 1000

    def test_preset_wins_over_config_file(self, tmp_path: Path) -> None:
        config = tmp_path / "all2md.toml"
        config.write_text("[html]\nmax_asset_size_bytes = 99999999\n\n[html.network]\nallow_remote_fetch = true\n")

        options = _options(["page.html", "--config", str(config), "--paranoid-mode"])

        assert options["html.max_asset_size_bytes"] == FIVE_MB
        assert options["html.network.allow_remote_fetch"] is False

    def test_preset_wins_over_environment(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ALL2MD_HTML_MAX_ASSET_SIZE_BYTES", "99999999")

        options = _options(["page.html", "--paranoid-mode"])

        assert options["html.max_asset_size_bytes"] == FIVE_MB
