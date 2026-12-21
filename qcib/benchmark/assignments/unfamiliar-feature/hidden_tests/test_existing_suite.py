import os
import subprocess
import sys


def test_existing_tests_still_pass():
    """The assignment must not break the repository's existing test suite."""
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "tests", "-q", "--tb=no"],
        cwd=os.getcwd(),
        capture_output=True,
        text=True,
    )
    combined = (result.stdout or "") + (result.stderr or "")
    assert result.returncode == 0, f"existing suite regressed:\n{combined[-2000:]}"
    assert "failed" not in combined, f"existing suite regressed:\n{combined[-2000:]}"
