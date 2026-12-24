import os
import subprocess
import sys


def _run(args):
    return subprocess.run(
        [sys.executable, "-m", "ledgerkit.cli"] + args,
        cwd=os.getcwd(),
        capture_output=True,
        text=True,
    )


def test_export_is_registered_in_the_standard_cli_tree():
    """Autonomy: the feature is wired into the existing argparse structure
    rather than bolted on as a separate entry point."""
    result = _run(["--help"])
    assert result.returncode == 0, result.stderr
    assert "export" in result.stdout


def test_export_subcommand_documents_its_own_options():
    result = _run(["export", "--help"])
    assert result.returncode == 0, result.stderr
    assert "--out" in result.stdout
