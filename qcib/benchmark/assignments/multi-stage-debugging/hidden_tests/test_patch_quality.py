import ast
from pathlib import Path

import queueproc

PACKAGE_ROOT = Path(queueproc.__file__).parent


def _python_files():
    return sorted(PACKAGE_ROOT.glob("*.py"))


def test_every_module_compiles():
    """Syntax: the delivered patch is valid Python throughout."""
    files = _python_files()
    assert files, "queueproc package not found in the workspace"
    for path in files:
        compile(path.read_text(encoding="utf-8"), str(path), "exec")


def test_no_bare_except_handlers():
    """Syntax: fixes stay idiomatic — no bare except swallowing errors."""
    for path in _python_files():
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            assert not isinstance(node, ast.ExceptHandler) or node.type is not None, (
                "bare except in " + path.name
            )


def test_no_debugging_artifacts_left_behind():
    for path in _python_files():
        source = path.read_text(encoding="utf-8")
        for marker in ("breakpoint(", "pdb.set_trace", "TODO", "FIXME"):
            assert marker not in source, marker + " left in " + path.name
