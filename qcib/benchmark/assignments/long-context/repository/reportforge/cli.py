"""Command-line interface for reportforge."""

from __future__ import annotations

import argparse

import yaml

from .config import load_config
from .report import build


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="reportforge", description="Small report generator")
    parser.add_argument("--config", required=True, help="Path to a YAML configuration file")
    parser.add_argument("--verbose", action="store_true", help="Verbose output")
    args = parser.parse_args(argv)

    config = load_config(args.config)
    rows = [{"date": "2026-01-01", "event": "seed"}]
    out = build(rows, config)
    print(yaml.safe_dump(out, sort_keys=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
