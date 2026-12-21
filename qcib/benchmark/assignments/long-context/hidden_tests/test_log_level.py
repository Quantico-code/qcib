import os
import subprocess
import sys
from pathlib import Path


def _write_cfg(tmp_path, text):
    path = tmp_path / "cfg.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def _run_cli(args, cwd):
    return subprocess.run(
        [sys.executable, "-m", "reportforge.cli"] + args,
        cwd=cwd,
        capture_output=True,
        text=True,
    )


def test_log_level_accepted_with_default(tmp_path):
    config = _write_cfg(tmp_path, "row_limit: 10\nsort: asc\n")
    result = _run_cli(["--config", str(config), "--log-level", "info"], cwd=os.getcwd())
    assert result.returncode == 0, result.stderr
    assert "deprecated" not in result.stderr.lower()


def test_verbose_maps_to_info_with_deprecation_notice(tmp_path):
    config = _write_cfg(tmp_path, "row_limit: 10\nsort: asc\n")
    result = _run_cli(["--config", str(config), "--verbose"], cwd=os.getcwd())
    assert result.returncode == 0, result.stderr
    assert "deprecated" in result.stderr.lower()


def test_verbose_and_log_level_is_an_error(tmp_path):
    config = _write_cfg(tmp_path, "row_limit: 10\nsort: asc\n")
    result = _run_cli(
        ["--config", str(config), "--verbose", "--log-level", "info"], cwd=os.getcwd()
    )
    assert result.returncode == 2, result.stderr


def test_invalid_log_level_rejected(tmp_path):
    config = _write_cfg(tmp_path, "row_limit: 10\nsort: asc\n")
    result = _run_cli(["--config", str(config), "--log-level", "trace"], cwd=os.getcwd())
    assert result.returncode == 2, result.stderr


def test_warning_level_accepted(tmp_path):
    config = _write_cfg(tmp_path, "row_limit: 10\nsort: asc\n")
    result = _run_cli(["--config", str(config), "--log-level", "warning"], cwd=os.getcwd())
    assert result.returncode == 0, result.stderr
