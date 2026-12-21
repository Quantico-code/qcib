from __future__ import annotations

import json
from pathlib import Path

from .models import Task


def save(tasks, path: str | Path) -> None:
    rows = [
        {
            "id": task.id,
            "payload": task.payload,
            "attempts": task.attempts,
            "status": task.status,
            "max_retries": task.max_retries,
        }
        for task in tasks
    ]
    Path(path).write_text(json.dumps(rows, indent=2), encoding="utf-8")


def load(path: str | Path) -> list[Task]:
    rows = json.loads(Path(path).read_text(encoding="utf-8"))
    return [
        Task(
            id=row["id"],
            payload=row["payload"],
            attempts=row["attempts"],
            status=row["status"],
            max_retries=row["max_retries"],
        )
        for row in rows
    ]
