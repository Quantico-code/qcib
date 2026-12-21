import json
import os
import subprocess
import sys
from pathlib import Path

LEDGER = [
    {"date": "2026-02-10", "description": "hardware", "amount": -120.5},
    {"date": "2026-01-05", "description": "coffee", "amount": -3.75},
    {"date": "2026-02-10", "description": "invoice", "amount": 400.0},
]


def _write_ledger(tmp_path):
    path = tmp_path / "ledger.json"
    path.write_text(json.dumps(LEDGER), encoding="utf-8")
    return path


def _run_cli(args, cwd):
    return subprocess.run(
        [sys.executable, "-m", "ledgerkit.cli"] + args,
        cwd=cwd,
        capture_output=True,
        text=True,
    )


def test_export_creates_sorted_csv(tmp_path):
    fixture = _write_ledger(tmp_path)
    out = tmp_path / "out.csv"
    result = _run_cli(["--file", str(fixture), "export", "--out", str(out)], cwd=os.getcwd())
    assert result.returncode == 0, result.stderr
    assert out.read_text(encoding="utf-8") == (
        "date,description,amount\n"
        "2026-01-05,coffee,-3.75\n"
        "2026-02-10,hardware,-120.50\n"
        "2026-02-10,invoice,400.00\n"
    )


def test_export_default_output_path(tmp_path):
    # The default --out is `export.csv`, relative to the CLI's working directory.
    fixture = _write_ledger(tmp_path)
    workspace = os.getcwd()
    result = _run_cli(["--file", str(fixture), "export"], cwd=workspace)
    assert result.returncode == 0, result.stderr
    exported = Path(workspace) / "export.csv"
    assert exported.exists(), "export should write ./export.csv by default"
    assert exported.read_text(encoding="utf-8").startswith("date,description,amount\n")
    exported.unlink()  # keep the workspace clean for later hidden tests

