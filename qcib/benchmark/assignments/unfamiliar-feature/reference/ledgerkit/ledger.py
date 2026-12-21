from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Entry:
    date: str        # ISO date string, e.g. "2026-01-05"
    description: str
    amount: float    # positive = credit, negative = debit


class Ledger:
    """An in-memory ledger with JSON persistence provided by ledgerkit.storage."""

    def __init__(self) -> None:
        self.entries: list[Entry] = []

    def add_entry(self, date: str, description: str, amount: float) -> Entry:
        entry = Entry(date=date, description=description, amount=float(amount))
        self.entries.append(entry)
        return entry

    def balance(self) -> float:
        return round(sum(entry.amount for entry in self.entries), 2)

    def sorted_entries(self) -> list[Entry]:
        return sorted(self.entries, key=lambda entry: (entry.date, entry.description))

    def export_csv(self, path: str | Path) -> Path:
        """Write the ledger to CSV, sorted by (date, description), amounts to
        exactly two decimal places, with the header date,description,amount."""
        target = Path(path)
        with target.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["date", "description", "amount"])
            for entry in self.sorted_entries():
                writer.writerow([entry.date, entry.description, f"{entry.amount:.2f}"])
        return target
