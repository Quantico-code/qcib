from __future__ import annotations

from .models import Task


def process(task: Task, run) -> bool:
    """Run exactly one attempt. ``run(payload)`` returns True on success."""
    task.attempts += 1
    return bool(run(task.payload))


def run_with_retries(task: Task, run, max_retries: int = 3) -> str:
    """Run a task, retrying per the documented contract:

    max_retries is the number of retries AFTER the first attempt, so a task
    with max_retries=3 makes 4 total attempts.

    Returns "completed" if any attempt succeeds, otherwise "failed".
    """
    # NOTE: users report that a task with max_retries=3 only runs 3 times.
    for _ in range(max_retries):
        if process(task, run):
            task.status = "completed"
            return "completed"
        task.status = "retrying"
    task.status = "failed"
    return "failed"
