"""Track A adapter for plain chat-completion endpoints without tool calling.

Single-shot: the assignment is sent as one prompt, the response is parsed for
fenced code blocks, and files are written through the executor. There is no
terminal access and no iteration, so this adapter can only attempt the parts
of an assignment that do not require running commands. It declares that
honestly and the runner reports the limitation instead of pretending.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Callable

import httpx

from .base import AdapterCapabilities, AssignmentRun, ToolRequest

_CODE_BLOCK = re.compile(r"```[a-zA-Z0-9_+-]*\n(?P<path>[^\n]+)\n(?P<content>.*?)```", re.DOTALL)

_PROMPT_TEMPLATE = """You are completing a software engineering assignment.

{dossier}

Assignment {assignment_id}:
{description}

Deliverables:
{deliverables}

Respond ONLY with one or more fenced blocks, each in the exact form:

```language
path: relative/path/to/file.py
<complete file content>
```

Do not add commentary outside the blocks."""


class HTTPChatAdapter:
    capabilities = AdapterCapabilities(
        identifier="http-chat",
        name="Plain chat endpoint (single-shot)",
        track="a",
        version="0.1.0",
        file_edit=True,
        terminal=False,
        multi_turn=False,
        context_window_tokens=None,
        notes=(
            "No tool calling and no command execution: the model answers once and "
            "QCIB extracts file blocks from the reply. Agentic assignments will "
            "score within these limits; the report states the limitation."
        ),
    )

    def __init__(self) -> None:
        self._model = ""
        self._endpoint = ""
        self._api_key: str | None = None
        self._assignment_timeout: int = 1800

    def initialise_session(self, context: dict[str, Any]) -> None:
        self._model = str(context.get("model") or "")
        self._endpoint = str(context.get("endpoint") or "")
        self._api_key = context.get("api_key")
        self._assignment_timeout = int(context.get("assignment_timeout") or 1800)
        if not self._endpoint:
            raise ValueError("http-chat requires an endpoint in the configuration.")

    def submit_assignment(
        self,
        assignment: dict[str, Any],
        workspace: Path,
        tool_executor: Callable[[ToolRequest], ToolResult],
    ) -> AssignmentRun:
        run = AssignmentRun(metadata={"adapter": self.capabilities.identifier})
        prompt = _PROMPT_TEMPLATE.format(
            dossier=assignment.get("context_dossier") or "",
            assignment_id=assignment["assignment_id"],
            description=assignment["description"],
            deliverables=assignment.get("deliverables_text", ""),
        )
        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        try:
            response = httpx.post(
                self._endpoint.rstrip("/") + "/chat/completions",
                json={
                    "model": self._model,
                    "messages": [{"role": "user", "content": prompt}],
                    "stream": False,
                },
                headers=headers,
                timeout=max(1.0, min(600.0, float(assignment.get("assignment_timeout") or self._assignment_timeout))),
            )
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
        except Exception as error:
            run.metadata["error"] = f"endpoint error: {error}"
            return run

        run.response_text = content
        for match in _CODE_BLOCK.finditer(content):
            request = ToolRequest(
                kind="write_file",
                arguments={"path": match.group("path").strip(), "content": match.group("content")},
            )
            result = tool_executor(request)
            run.tool_calls.append(request)
            if result.ok:
                run.files_written.append(request.arguments["path"])
        run.metadata["limitation"] = "single-shot chat: no command execution, no iteration"
        return run

    def collect_metadata(self) -> dict[str, Any]:
        return {"harness": self.capabilities.identifier, "model": self._model}
