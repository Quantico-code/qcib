"""The QCIB harness adapter contract (version ``adapter-1``).

Four distinct things must not be confused:

* a **model endpoint** — something that turns prompts into text;
* a **coding agent** — software that can plan, edit files and run commands;
* a **harness** — the surrounding system that connects a model to tools;
* a **model-plus-harness system** — what Track B evaluates as a whole.

A plain chat-completion endpoint is *not* automatically an agent. Adapters must
declare their capabilities honestly; the runner refuses assignments a harness
cannot genuinely perform rather than pretending.

The contract is versioned: breaking changes bump ``ADAPTER_CONTRACT_VERSION``
in ``qcib/__init__.py`` and are documented in docs/adapters.md.
"""

from __future__ import annotations

import abc
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional


@dataclass
class AdapterCapabilities:
    """What an adapter can honestly do. The runner checks these before work."""

    identifier: str
    name: str
    track: str  # "a" (standardised) or "b" (native)
    version: str = "0"
    file_edit: bool = False
    terminal: bool = False
    multi_turn: bool = False
    context_window_tokens: Optional[int] = None
    notes: str = ""

    def supports(self, needs_terminal: bool, needs_files: bool) -> tuple[bool, str]:
        """Return (ok, reason). Assignments are refused, not silently degraded."""
        if needs_files and not self.file_edit:
            return False, "harness cannot edit files"
        if needs_terminal and not self.terminal:
            return False, "harness cannot execute commands"
        return True, ""


@dataclass
class ToolRequest:
    """A request the harness makes of the benchmark environment."""

    kind: str  # list_files | read_file | write_file | run_command | finish
    arguments: dict[str, Any] = field(default_factory=dict)


@dataclass
class ToolResult:
    ok: bool
    output: str = ""
    # Structured side-effects the runner records as observable behaviour:
    files_written: list[str] = field(default_factory=list)
    command: Optional[str] = None
    exit_code: Optional[int] = None
    timed_out: bool = False


@dataclass
class AssignmentRun:
    """Everything one assignment execution produced."""

    response_text: str = ""
    tool_calls: list[ToolRequest] = field(default_factory=list)
    files_written: list[str] = field(default_factory=list)
    commands_run: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


class HarnessAdapter(abc.ABC):
    """The versioned adapter contract.

    Implementations must be honest: declare real capabilities, raise or report
    limitations instead of degrading silently, and never invent results.
    """

    capabilities: AdapterCapabilities

    def initialise_session(self, context: dict[str, Any]) -> None:
        """Prepare the harness. ``context`` carries the run configuration:
        model, endpoint, api key (if the harness needs one), context target,
        working directory and limits. Default: no-op."""

    @abc.abstractmethod
    def submit_assignment(
        self,
        assignment: dict[str, Any],
        workspace: Path,
        tool_executor,
    ) -> AssignmentRun:
        """Execute one assignment.

        ``tool_executor`` is a callable the adapter uses to interact with the
        benchmark environment: pass a ToolRequest, receive a ToolResult.
        File writes and command executions performed through the executor are
        recorded and later scored. Whatever the adapter does *outside* the
        executor is its own responsibility and is not observable to QCIB.
        """

    def provide_tool_result(self, request: ToolRequest) -> ToolResult:
        """Fallback hook for adapters that drive their own tool loop
        externally (Track B). Default: unsupported."""

    def collect_response(self) -> str:
        """Final answer text, if any. Default: empty string."""
        return ""

    def collect_metadata(self) -> dict[str, Any]:
        """Harness name/version, model identifier and anything else that must
        be recorded with the result."""
        return {}

    def terminate_session(self) -> None:
        """Release resources. Default: no-op."""
