"""Session persistence: every run is a resumable, versioned record on disk."""

from __future__ import annotations

import json
import secrets
import time
from pathlib import Path
from typing import Any, Optional

from pydantic import BaseModel, Field

SESSIONS_ROOT = Path.home() / ".qcib" / "sessions"


class AssignmentState(BaseModel):
    assignment_id: str
    status: str = "waiting"  # waiting | running | completed | failed
    started_at: Optional[float] = None
    finished_at: Optional[float] = None
    repetition: int = 1
    error: Optional[str] = None
    result: dict[str, Any] = Field(default_factory=dict)


class SessionState(BaseModel):
    session_id: str
    created_at: float = Field(default_factory=time.time)
    qcib_version: str
    scoring_version: str
    task_suite_version: str
    harness: str
    harness_version: str = ""
    track: str = "a"
    model: str = ""
    endpoint: Optional[str] = None
    context: str = "default"
    repetitions: int = 1
    exec_timeout: int = 600
    assignment_timeout: int = 1800
    memory_limit: str = "1g"
    cpu_limit: str = "1.0"
    submit_endpoint: Optional[str] = None
    assignments: list[AssignmentState] = Field(default_factory=list)
    report: Optional[dict[str, Any]] = None
    submitted: bool = False

    # ── paths ────────────────────────────────────────────────────────

    def directory(self, root: Optional[Path] = None) -> Path:
        return Path(root or SESSIONS_ROOT) / self.session_id

    def workspace(self, assignment_id: str, repetition: int, root: Optional[Path] = None) -> Path:
        """Fresh per-attempt working directory for one assignment."""
        path = self.directory(root) / "workspaces" / f"{assignment_id}-r{repetition}"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def state_path(self, root: Optional[Path] = None) -> Path:
        return self.directory(root) / "state.json"

    def reports_dir(self, root: Optional[Path] = None) -> Path:
        path = self.directory(root) / "reports"
        path.mkdir(parents=True, exist_ok=True)
        return path

    # ── persistence ──────────────────────────────────────────────────

    def save(self, root: Optional[Path] = None) -> None:
        path = self.state_path(root)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.model_dump(mode="json"), indent=2), encoding="utf-8")

    @classmethod
    def load(cls, session_id: str, root: Optional[Path] = None) -> "SessionState":
        path = Path(root or SESSIONS_ROOT) / session_id / "state.json"
        return cls.model_validate(json.loads(path.read_text(encoding="utf-8")))

    @staticmethod
    def list_sessions(root: Optional[Path] = None) -> list[str]:
        base = Path(root or SESSIONS_ROOT)
        if not base.exists():
            return []
        return sorted(
            (p.name for p in base.iterdir() if (p / "state.json").exists()),
            reverse=True,
        )

    @staticmethod
    def new_id() -> str:
        return f"QCIB-{secrets.token_hex(2).upper()}"


def find_session(prefix: str, root: Optional[Path] = None) -> SessionState:
    """Resolve a session by exact id or unique prefix."""
    base = Path(root or SESSIONS_ROOT)
    matches = [s for s in SessionState.list_sessions(base) if s.startswith(prefix)]
    if not matches:
        raise KeyError(f"No session matching '{prefix}'. Run `qcib results` to list sessions.")
    if len(matches) > 1:
        raise KeyError(f"'{prefix}' is ambiguous: {', '.join(matches)}")
    return SessionState.load(matches[0], base)
