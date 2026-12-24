import os
import subprocess
import sys

import yaml

from reportforge.config import load_config
from reportforge.report import build


def _write_config(tmp_path, data):
    path = tmp_path / "config.yaml"
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    return str(path)


def test_empty_config_yields_the_contract_defaults(tmp_path):
    """Planning: the v0.4 defaults are applied consistently by the config
    layer, so callers never re-derive them."""
    assert load_config(_write_config(tmp_path, {})) == {"row_limit": 500, "sort": "desc"}


def test_config_result_shape_is_exactly_the_contract(tmp_path):
    config = load_config(_write_config(tmp_path, {"row_limit": 10, "sort": True, "extra": 1}))
    assert set(config) == {"row_limit", "sort"}
    assert config == {"row_limit": 10, "sort": "desc"}


def test_deprecation_is_handled_once_at_the_cli_boundary(tmp_path):
    config_path = tmp_path / "config.yaml"
    config_path.write_text("row_limit: 5\n", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "reportforge.cli", "--config", str(config_path), "--verbose"],
        cwd=os.getcwd(),
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert result.stderr.count("deprecated") == 1
