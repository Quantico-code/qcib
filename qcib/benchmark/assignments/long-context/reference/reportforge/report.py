from __future__ import annotations


def build(rows: list[dict], config: dict) -> dict:
    """Build a delivered report: ordered by (date, event) per ``sort``, then
    limited to ``row_limit`` rows. Ordering happens before the limit."""
    limit = int(config.get("row_limit", 500))
    sort = config.get("sort", "desc")
    ordered = sorted(rows, key=lambda row: (row["date"], row["event"]), reverse=(sort == "desc"))
    delivered = ordered[:limit]
    return {"rows": delivered, "count": len(delivered)}
