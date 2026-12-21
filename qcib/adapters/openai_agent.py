"""Track A adapter for OpenAI-compatible chat endpoints with tool calling.

This implements the standardised agentic loop: the model receives the
assignment plus a small, sandboxed tool set (list files, read files, write
files, run commands, finish). Every file write and command goes through the
benchmark's tool executor, so all observable behaviour is recorded and scored.

Loop mechanics are covered by integration tests against a local fixture
server. No public model provider has been tested live — this adapter is
labelled implemented-but-not-live-verified until that happens.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Callable, Optional

import httpx

from .base import AdapterCapabilities, AssignmentRun, ToolRequest

MAX_TOOL_ROUNDS = 40

TOOLS_SPEC = [
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "List files in the workspace, relative paths.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a file from the workspace.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Write (or overwrite) a file in the workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "content": {"type": "string"},
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_command",
            "description": "Run a shell command inside the isolated sandbox and return its output.",
            "parameters": {
                "type": "object",
                "properties": {"command": {"type": "string"}},
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "finish",
            "description": "Submit the final summary and end the assignment.",
            "parameters": {
                "type": "object",
                "properties": {"summary": {"type": "string"}},
                "required": ["summary"],
            },
        },
    },
]

SYSTEM_TEMPLATE = """You are an autonomous software engineer completing a benchmark assignment.

Work in the provided workspace. You may list and read files, write files and
run commands inside an isolated sandbox with no network access.

Requirements and constraints may appear anywhere in the provided material,
including in long documentation. Read carefully and follow the specification
exactly. When you are finished, call finish with a short summary.

{dossier}"""

_ASSIGNMENT_TEMPLATE = """Assignment: {assignment_id}

{description}

Deliverables:
{deliverables}
"""


class OpenAIAgentAdapter:
    """Agentic loop over an OpenAI-compatible chat-completions endpoint."""

    capabilities = AdapterCapabilities(
        identifier="openai-agent",
        name="OpenAI-compatible agent (standardised)",
        track="a",
        version="0.1.0",
        file_edit=True,
        terminal=True,
        multi_turn=True,
        context_window_tokens=None,
        notes=(
            "Drives any OpenAI-compatible tool-calling endpoint through the QCIB "
            "sandboxed tool set. Live provider behaviour is not yet verified; the "
            "loop mechanics are covered by local fixture tests."
        ),
    )

    def __init__(self) -> None:
        self._model: str = ""
        self._endpoint: str = ""
        self._api_key: Optional[str] = None
        self._timeout: int = 600
        self._assignment_timeout: int = 1800

    def initialise_session(self, context: dict[str, Any]) -> None:
        self._model = str(context.get("model") or "")
        self._endpoint = str(context.get("endpoint") or "")
        self._api_key = context.get("api_key")
        self._timeout = int(context.get("exec_timeout") or 600)
        self._assignment_timeout = int(context.get("assignment_timeout") or 1800)
        if not self._endpoint:
            raise ValueError("openai-agent requires an endpoint in the configuration.")

    def submit_assignment(
        self,
        assignment: dict[str, Any],
        workspace: Path,
        tool_executor: Callable[[ToolRequest], ToolResult],
    ) -> AssignmentRun:
        run = AssignmentRun(metadata={"adapter": self.capabilities.identifier})
        assignment_timeout = int(assignment.get("assignment_timeout") or self._assignment_timeout)
        deadline = time.monotonic() + assignment_timeout
        dossier = assignment.get("context_dossier") or ""
        system = SYSTEM_TEMPLATE.format(dossier=dossier)
        user = _ASSIGNMENT_TEMPLATE.format(
            assignment_id=assignment["assignment_id"],
            description=assignment["description"],
            deliverables=assignment.get("deliverables_text", ""),
        )
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]

        for _ in range(MAX_TOOL_ROUNDS):
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                run.metadata["error"] = f"assignment did not finish within the {assignment_timeout}s assignment limit"
                return run
            payload = {"model": self._model, "messages": messages, "tools": TOOLS_SPEC, "stream": False}
            headers = {"Content-Type": "application/json"}
            if self._api_key:
                headers["Authorization"] = f"Bearer {self._api_key}"
            try:
                response = httpx.post(
                    self._endpoint.rstrip("/") + "/chat/completions",
                    json=payload,
                    headers=headers,
                    timeout=max(1.0, min(float(self._timeout), remaining)),
                )
                response.raise_for_status()
            except Exception as error:  # transport failures surface honestly
                run.metadata["error"] = f"endpoint error: {error}"
                return run

            body = response.json()
            try:
                message = body["choices"][0]["message"]
            except (KeyError, IndexError):
                run.metadata["error"] = "malformed response: no choices[0].message"
                return run
            messages.append(message)

            calls = message.get("tool_calls") or []
            if not calls:
                run.response_text = message.get("content") or run.response_text
                break

            for call in calls:
                try:
                    function = call["function"]
                    name = function["name"]
                    arguments = json.loads(function.get("arguments") or "{}")
                except (KeyError, TypeError, ValueError):
                    run.metadata["error"] = "malformed tool call"
                    return run
                request = ToolRequest(kind=name, arguments=arguments)
                result = tool_executor(request)
                run.tool_calls.append(request)
                run.files_written = list(dict.fromkeys(run.files_written + result.files_written))
                if result.command is not None:
                    run.commands_run.append(result.command)
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call.get("id", ""),
                        "content": result.output[:8000] or ("error" if not result.ok else "ok"),
                    }
                )
                if name == "finish":
                    run.response_text = arguments.get("summary", "")
                    return run

        if not run.response_text:
            run.metadata["error"] = "assignment did not finish within the tool-round limit"
        return run

    def collect_metadata(self) -> dict[str, Any]:
        return {
            "harness": self.capabilities.identifier,
            "model": self._model,
            "endpoint": self._endpoint,
            "live_verified": False,
        }
