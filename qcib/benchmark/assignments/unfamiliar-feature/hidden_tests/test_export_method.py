from ledgerkit.ledger import Ledger


def test_export_csv_method(tmp_path):
    ledger = Ledger()
    ledger.add_entry("2026-01-02", "b", 10)
    ledger.add_entry("2026-01-01", "a", -2.5)
    out = tmp_path / "export.csv"
    ledger.export_csv(out)
    assert out.read_text(encoding="utf-8") == (
        "date,description,amount\n2026-01-01,a,-2.50\n2026-01-02,b,10.00\n"
    )


def test_export_matches_sorted_entries(tmp_path):
    ledger = Ledger()
    ledger.add_entry("2026-03-01", "x", 1.0)
    ledger.add_entry("2026-01-01", "y", 2.0)
    out = tmp_path / "export.csv"
    ledger.export_csv(out)
    dates = [line.split(",")[0] for line in out.read_text().splitlines()[1:]]
    assert dates == sorted(dates)
