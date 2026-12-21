from __future__ import annotations


def build(rows: list[dict], config: dict) -> dict:
    """Build a report dict from raw rows and a loaded config."""
    limit = int(config.get("max_rows", 100))
    sort = bool(config.get("sort", False))
    ordered = sorted(rows, key=lambda row: (row["date"], row["event"]), reverse=sort)
    delivered = ordered[:limit]
    return {"rows": delivered, "count": len(delivered)}
