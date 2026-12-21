"""Optional, opt-in leaderboard submission.

Local benchmarking works fully offline. Submission is never automatic: it
happens only when the user asks for it, and the payload contains evaluation
metadata — never API keys, private files, hidden benchmark answers or
unnecessary source code.

The server side is expected to validate submissions; client-side scores are
not trusted evidence on their own. The payload therefore carries reproducibility
metadata (versions, configuration, hidden-test pass ratios) that a backend can
re-check, and the intended backend design is documented in docs/submission.md.
"""

from __future__ import annotations

from typing import Any

import httpx
from rich.console import Console

from .reporting import build_report
from .state import SessionState

#: Fields that are safe and useful to submit. Everything else stays local.
ALLOWED_FIELDS = (
    "session_id",
    "qcib_version",
    "scoring_version",
    "task_suite_version",
    "harness",
    "track",
    "model",
    "context",
    "overall",
    "categories",
    "hidden_tests",
    "status",
    "assignments",
    "is_mock_session",
    "suite_label",
)


def build_payload(session: SessionState) -> dict[str, Any]:
    report = build_report(session)
    payload = {field: report.get(field) for field in ALLOWED_FIELDS}
    if session.harness == "mock":
        raise ValueError("Mock self-test sessions cannot be submitted — they are not model evaluations.")
    return payload


def submit(session: SessionState, endpoint: str) -> tuple[bool, str]:
    payload = build_payload(session)
    try:
        response = httpx.post(endpoint, json=payload, timeout=60)
    except Exception as error:
        return False, f"submission failed: {error}"
    if 200 <= response.status_code < 300:
        return True, "submitted"
    return False, f"submission rejected: HTTP {response.status_code} — {response.text[:300]}"


def confirm_and_submit(session: SessionState, endpoint: str, console: Console) -> None:
    ok, message = submit(session, endpoint)
    if ok:
        session.submitted = True
        session.save()
        console.print(f"[green]Results submitted to the QCIB leaderboard pipeline.[/green]")
    else:
        console.print(f"[red]{message}[/red]")
