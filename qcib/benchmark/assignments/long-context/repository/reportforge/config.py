from __future__ import annotations

import yaml


def load_config(path: str) -> dict:
    """Load a reportforge configuration file (pre-0.4 behaviour)."""
    with open(path, "r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    return {
        "max_rows": data.get("max_rows", 100),
        "sort": data.get("sort", False),
    }
