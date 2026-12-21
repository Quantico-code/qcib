from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Task:
    id: str
    payload: str
    attempts: int = 0
    status: str = "pending"  # pending | retrying | completed | failed
    # max_retries counts retries AFTER the first attempt, so a task with
    # max_retries=3 makes 4 total attempts (1 initial + 3 retries).
    max_retries: int = 3
