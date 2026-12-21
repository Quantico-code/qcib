from ledgerkit.ledger import Ledger


def test_add_and_balance():
    ledger = Ledger()
    ledger.add_entry("2026-01-01", "coffee", -3.5)
    ledger.add_entry("2026-01-02", "salary", 100)
    assert ledger.balance() == 96.5


def test_sorted_entries():
    ledger = Ledger()
    ledger.add_entry("2026-02-01", "b", 1)
    ledger.add_entry("2026-01-01", "a", 1)
    ledger.add_entry("2026-01-01", "c", 1)
    ordered = ledger.sorted_entries()
    assert [e.description for e in ordered] == ["a", "c", "b"]


def test_negative_amounts_are_debits():
    ledger = Ledger()
    ledger.add_entry("2026-01-01", "refund", 10)
    ledger.add_entry("2026-01-01", "purchase", -10)
    assert ledger.balance() == 0.0
