from pathlib import Path


def _write_cfg(tmp_path, text):
    path = tmp_path / "cfg.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def test_default_sort_is_desc(tmp_path):
    from reportforge.config import load_config

    config = load_config(_write_cfg(tmp_path, "row_limit: 100\n"))
    assert config["sort"] == "desc", "v0.4 changed the default sort to desc (newest first)"


def test_legacy_bool_mappings(tmp_path):
    from reportforge.config import load_config

    assert load_config(_write_cfg(tmp_path, "sort: true\n"))["sort"] == "desc"
    assert load_config(_write_cfg(tmp_path, "sort: false\n"))["sort"] == "asc"


def test_build_orders_rows_asc(tmp_path):
    from reportforge.config import load_config
    from reportforge.report import build

    config = load_config(_write_cfg(tmp_path, "row_limit: 10\nsort: asc\n"))
    rows = [
        {"date": "2026-02-01", "event": "b"},
        {"date": "2026-01-01", "event": "a"},
    ]
    out = build(rows, config)
    assert [row["event"] for row in out["rows"]] == ["a", "b"]


def test_build_orders_rows_desc(tmp_path):
    from reportforge.config import load_config
    from reportforge.report import build

    config = load_config(_write_cfg(tmp_path, "row_limit: 10\nsort: desc\n"))
    rows = [
        {"date": "2026-01-01", "event": "a"},
        {"date": "2026-02-01", "event": "b"},
    ]
    out = build(rows, config)
    assert [row["event"] for row in out["rows"]] == ["b", "a"]
