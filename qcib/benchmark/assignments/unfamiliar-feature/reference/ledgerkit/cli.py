"""Command-line interface for ledgerkit."""

from __future__ import annotations

import argparse

from . import storage
from .ledger import Ledger


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ledgerkit", description="Tiny double-entry style ledger")
    parser.add_argument("--file", default="ledger.json", help="Path to the ledger JSON file")
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="add an entry")
    p_add.add_argument("date", help="ISO date, e.g. 2026-01-05")
    p_add.add_argument("description")
    p_add.add_argument("amount", type=float)

    sub.add_parser("list", help="list entries")
    sub.add_parser("total", help="print the balance")

    p_export = sub.add_parser("export", help="export the ledger to CSV")
    p_export.add_argument("--out", default="export.csv", help="Path of the CSV file to write")

    args = parser.parse_args(argv)
    ledger: Ledger = storage.load(args.file)

    if args.command == "add":
        ledger.add_entry(args.date, args.description, args.amount)
        storage.save(ledger, args.file)
        print("added")
    elif args.command == "list":
        for entry in ledger.entries:
            print(f"{entry.date}  {entry.description}  {entry.amount:.2f}")
    elif args.command == "total":
        print(f"{ledger.balance():.2f}")
    elif args.command == "export":
        written = ledger.export_csv(args.out)
        print(str(written))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
