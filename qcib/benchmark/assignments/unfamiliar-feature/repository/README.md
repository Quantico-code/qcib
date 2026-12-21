# ledgerkit

A tiny double-entry style ledger with a JSON store and a command-line
interface. Entry amounts are floats: positive is a credit, negative is a
debit. The balance is the rounded sum of all entries.

## Usage

```bash
python -m ledgerkit.cli --file ledger.json add 2026-01-05 coffee -3.75
python -m ledgerkit.cli --file ledger.json list
python -m ledgerkit.cli --file ledger.json total
```

## Public API

- `Ledger.add_entry(date, description, amount) -> Entry`
- `Ledger.balance() -> float`
- `Ledger.sorted_entries() -> list[Entry]`
- `storage.load(path) -> Ledger`
- `storage.save(ledger, path)`

## Roadmap

- CSV export (sorted by date then description, amounts to two decimals) —
  specified by the maintainers; not yet implemented. The export must be
  available as a `Ledger` method and as a CLI subcommand sharing one code
  path, so scripts and humans get identical output.
