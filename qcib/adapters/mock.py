"""Self-test adapter. Applies bundled reference solutions for the pilot
assignments so the full pipeline (workspace, sandbox, hidden tests, scoring,
reports) can be validated end-to-end without any network or model.

This adapter is NOT a model and must never be used for leaderboard runs:
its results are a plumbing check, not an evaluation. Reports generated with
the mock harness are labelled accordingly.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Optional

from .base import AdapterCapabilities, AssignmentRun, ToolRequest, ToolResult

_REFERENCE_ROOT = Path(__file__).resolve().parent.parent / "benchmark" / "assignments"


class MockHarness:
    """Applies the bundled reference solution for a pilot assignment."""

    capabilities = AdapterCapabilities(
        identifier="mock",
        name="Mock self-test harness",
        track="a",
        version="0.1.0",
        file_edit=True,
        terminal=True,
        multi_turn=False,
        context_window_tokens=None,
        notes="Applies bundled reference solutions. Self-test only — never use for leaderboard runs.",
    )

    def __init__(self) -> None:
        self._assignment_id: Optional[str] = None

    def initialise_session(self, context: dict[str, Any]) -> None:
        self._assignment_id = None

    def submit_assignment(
        self,
        assignment: dict[str, Any],
        workspace: Path,
        tool_executor: Callable[[ToolRequest], ToolResult],
    ) -> AssignmentRun:
        self._assignment_id = assignment["assignment_id"]
        reference_dir = _REFERENCE_ROOT / self._assignment_id / "reference"
        run = AssignmentRun(metadata={"adapter": "mock", "reference": self._assignment_id})

        if not reference_dir.exists():
            run.response_text = (
                f"No reference solution is bundled for '{self._assignment_id}'. "
                "The mock harness can only execute the pilot assignments."
            )
            return run

        for path in sorted(reference_dir.rglob("*")):
            if path.is_file():
                relative = path.relative_to(reference_dir)
                request = ToolRequest(
                    kind="write_file",
                    arguments={"path": relative.as_posix(), "content": path.read_text(encoding="utf-8")},
                )
                result: ToolResult = tool_executor(request)
                if not result.ok:
                    run.metadata["error"] = f"write failed for {relative}: {result.output}"
                    return run
                run.files_written.append(relative.as_posix())

        run.response_text = "Reference solution applied by the mock self-test harness."
        run.metadata["honest_note"] = "Mock harness — not a model evaluation."
        return run

    def collect_metadata(self) -> dict[str, Any]:
        return {"harness": "mock", "honest_note": "self-test only"}

    def terminate_session(self) -> None:
        self._assignment_id = None
