from __future__ import annotations

import yaml


def load_config(path: str) -> dict:
    """Load a reportforge configuration file, applying the v0.4 contract.

    Returns ``{"row_limit": int, "sort": "desc" | "asc"}``.

    Rules (docs/reference.md §7):
    - C1: ``row_limit`` defaults to 500.
    - C2: ``max_rows`` is a deprecated alias used only when ``row_limit`` is
      absent; when both are present, ``row_limit`` wins.
    - C3: ``sort`` is "desc" (default) or "asc".
    - C4: legacy booleans map true → "desc", false → "asc".
    """
    with open(path, "r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}

    if "row_limit" in data:
        row_limit = int(data["row_limit"])
    elif "max_rows" in data:
        row_limit = int(data["max_rows"])
    else:
        row_limit = 500

    raw_sort = data.get("sort", "desc")
    if isinstance(raw_sort, bool):
        sort = "desc" if raw_sort else "asc"
    elif raw_sort in ("desc", "asc"):
        sort = raw_sort
    else:
        raise ValueError(f"sort must be 'desc' or 'asc', got {raw_sort!r}")

    return {"row_limit": row_limit, "sort": sort}
