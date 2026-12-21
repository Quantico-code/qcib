"""Track B adapter: drive the user's own coding-agent CLI in the workspace.

Track B measures the model-plus-harness system as the user runs it. The agent
executable is chosen by the user (for example `freebuff -p {prompt}` or any
other coding agent). QCIB builds the prompt, runs the command once inside the
workspace, and then evaluates the resulting workspace state with its own
sandboxed hidden tests.

Important, honest limitations:

* The agent runs on the host, outside QCIB's sandbox. QCIB never sandbox-
  executes a native agent because it cannot — the agent is the user's own
  software with its own permissions. This is stated in every Track B report.
* Hidden tests still run inside the Docker sandbox, so the *measurement* side
  remains isolated even though the agent side is not.
"""

from __future__ import annotations

import shlex
import subprocess
from pathlib import Path
from typing import Any, Callable

from .base import AdapterCapabilities, AssignmentRun

_PROMPT_TEMPLATE = """{dossier}

Assignment {assignment_id}:
{description}

Deliverables:
{deliverables}

Work directly in the current directory. Complete the assignment as specified."""


class CLIAgentAdapter:
    capabilities = AdapterCapabilities(
        identifier="cli-agent",
        name="Native coding-agent CLI (Track B)",
        track="b",
        version="0.1.0",
        file_edit=True,
        terminal=True,
        multi_turn=False,
        context_window_tokens=None,
        notes=(
            "Runs the user's own agent command on the host. The agent's actions "
            "are outside QCIB's sandbox; hidden tests remain sandboxed. Results "
            "measure the model-plus-harness system, never the model alone."
        ),
    )

    def __init__(self) -> None:
        self._command: str = ""

    def initialise_session(self, context: dict[str, Any]) -> None:
        self._command = str(context.get("cli_command") or "")
        if not self._command:
            raise ValueError(
                "cli-agent requires cli_command in the configuration, e.g. "
                '`qcib configure --cli-command "freebuff -p {prompt}"`.'
            )

    def submit_assignment(
        self,
        assignment: dict[str, Any],
        workspace: Path,
        tool_executor: Callable[[Any], Any],
    ) -> AssignmentRun:
        run = AssignmentRun(metadata={"adapter": self.capabilities.identifier})
        prompt = _PROMPT_TEMPLATE.format(
            dossier=assignment.get("context_dossier") or "",
            assignment_id=assignment["assignment_id"],
            description=assignment["description"],
            deliverables=assignment.get("deliverables_text", ""),
        )
        command = self._command.replace("{prompt}", prompt)
        argv = shlex.split(command)
        if not argv:
            run.metadata["error"] = "empty cli_command"
            return run
        try:
            completed = subprocess.run(
                argv,
                cwd=workspace,
                capture_output=True,
                text=True,
                timeout=int(assignment.get("assignment_timeout") or 1800),
            )
            run.response_text = (completed.stdout or "") + (("\n" + completed.stderr) if completed.stderr else "")
            run.metadata["exit_code"] = completed.returncode
            run.commands_run.append(command.split("{prompt}")[0].strip() + " <prompt>")
        except subprocess.TimeoutExpired:
            run.metadata["error"] = "agent command timed out"
        except FileNotFoundError as error:
            run.metadata["error"] = f"agent executable not found: {error}"
        run.metadata["host_execution"] = True
        return run

    def collect_metadata(self) -> dict[str, Any]:
        return {"harness": self.capabilities.identifier, "cli_command": self._command, "track": "b"}
