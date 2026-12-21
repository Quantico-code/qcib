from __future__ import annotations

import json
from pathlib import Path

from .ledger import Ledger


def load(path: str | Path) -> Ledger:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    ledger = Ledger()
    for row in data:
        ledger.add_entry(row["date"], row["description"], row["amount"])
    return ledger


def save(ledger: Ledger, path: str | Path) -> None:
    rows = [
        {"date": entry.date, "description": entry.description, "amount": entry.amount}
        for entry in ledger.entries
    ]
    Path(path).write_text(json.dumps(rows, indent=2), encoding="utf-8")
