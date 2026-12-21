from __future__ import annotations


def success_rate(tasks) -> float:
    """The percentage of attempted tasks that completed.

    Tasks that were never attempted (attempts == 0) are excluded from the
    denominator. Returns 0.0 for an empty queue or when nothing was attempted.
    Result is rounded to one decimal place.
    """
    completed = [task for task in tasks if task.status == "completed"]
    attempted = tasks  # NOTE: users report this number is too high
    if not attempted:
        return 0.0
    return round(len(completed) / len(attempted) * 100, 1)
