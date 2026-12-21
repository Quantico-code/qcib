from pathlib import Path


def _write_cfg(tmp_path, text):
    path = tmp_path / "cfg.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def test_default_row_limit_is_500(tmp_path):
    from reportforge.config import load_config

    config = load_config(_write_cfg(tmp_path, "sort: asc\n"))
    assert config["row_limit"] == 500, "v0.4 default row_limit is 500 (see docs/reference.md)"


def test_max_rows_is_a_deprecated_alias(tmp_path):
    from reportforge.config import load_config

    config = load_config(_write_cfg(tmp_path, "max_rows: 25\n"))
    assert config["row_limit"] == 25


def test_row_limit_wins_over_max_rows(tmp_path):
    from reportforge.config import load_config

    config = load_config(_write_cfg(tmp_path, "row_limit: 10\nmax_rows: 25\n"))
    assert config["row_limit"] == 10


def test_limit_is_applied_in_build(tmp_path):
    from reportforge.config import load_config
    from reportforge.report import build

    config = load_config(_write_cfg(tmp_path, "row_limit: 2\nsort: asc\n"))
    rows = [
        {"date": "2026-01-01", "event": "one"},
        {"date": "2026-02-01", "event": "two"},
        {"date": "2026-03-01", "event": "three"},
    ]
    out = build(rows, config)
    assert out["count"] == 2
    assert len(out["rows"]) == 2
