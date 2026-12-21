"""Command-line interface for reportforge."""

from __future__ import annotations

import argparse
import sys

import yaml

from .config import load_config
from .report import build


def main(argv: list[str] | None = None) -> int:
    raw = argv if argv is not None else sys.argv[1:]
    parser = argparse.ArgumentParser(prog="reportforge", description="Small report generator")
    parser.add_argument("--config", required=True, help="Path to a YAML configuration file")
    parser.add_argument("--log-level", choices=["debug", "info", "warning"], default="info")
    parser.add_argument("--verbose", action="store_true", help="Deprecated: use --log-level")
    args = parser.parse_args(raw)

    if args.verbose and any(flag == "--log-level" or flag.startswith("--log-level=") for flag in raw):
        parser.error("--verbose and --log-level are mutually exclusive")
    if args.verbose:
        print("warning: --verbose is deprecated; use --log-level instead", file=sys.stderr)

    config = load_config(args.config)
    rows = [{"date": "2026-01-01", "event": "seed"}]
    out = build(rows, config)
    print(yaml.safe_dump(out, sort_keys=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
