"""Integration tests for the OpenAI-compatible agentic loop, driven against a
local fixture HTTP server. This tests the adapter contract and loop mechanics —
NOT a live model provider."""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from qcib.adapters.openai_agent import OpenAIAgentAdapter


class _Handler(BaseHTTPRequestHandler):
    script: list[dict] = []

    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("Content-Length", 0))
        self.rfile.read(length)
        step = _Handler.script.pop(0) if _Handler.script else {
            "choices": [{"message": {"role": "assistant", "content": "done"}}]
        }
        body = json.dumps(step).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):  # silence test output
        pass


@pytest.fixture()
def fixture_server():
    _Handler.script = [
        {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "tool_calls": [
                            {
                                "id": "call-1",
                                "function": {
                                    "name": "write_file",
                                    "arguments": json.dumps({"path": "notes/hello.txt", "content": "hello"}),
                                },
                            }
                        ],
                    }
                }
            ]
        },
        {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "tool_calls": [
                            {
                                "id": "call-2",
                                "function": {"name": "finish", "arguments": json.dumps({"summary": "done"})},
                            }
                        ],
                    }
                }
            ]
        },
    ]
    server = HTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}/v1"
    server.shutdown()
    thread.join()


class _RecordingExecutor:
    """Minimal tool executor matching the runner's contract for writes."""

    def __init__(self, workspace: Path):
        self.workspace = workspace
        self.files_written: list[str] = []

    def __call__(self, request):
        if request.kind == "write_file":
            path = self.workspace / request.arguments["path"]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(request.arguments["content"], encoding="utf-8")
            self.files_written.append(request.arguments["path"])
            result = {"ok": True, "output": "wrote", "files_written": [request.arguments["path"]]}
        else:
            result = {"ok": True, "output": "ok", "files_written": []}

        class ToolResult:
            pass

        instance = ToolResult()
        instance.ok = result["ok"]
        instance.output = result["output"]
        instance.files_written = result["files_written"]
        instance.command = None
        instance.exit_code = None
        instance.timed_out = False
        return instance


def test_agent_loop_writes_files_and_finishes(tmp_path, fixture_server):
    adapter = OpenAIAgentAdapter()
    adapter.initialise_session({"model": "fixture-model", "endpoint": fixture_server, "api_key": None})

    workspace = tmp_path / "workspace"
    workspace.mkdir()
    executor = _RecordingExecutor(workspace)

    run = adapter.submit_assignment(
        {"assignment_id": "fixture", "description": "d", "deliverables_text": "", "context_dossier": ""},
        workspace,
        executor,
    )
    assert run.response_text == "done"
    assert run.files_written == ["notes/hello.txt"]
    assert (workspace / "notes" / "hello.txt").read_text(encoding="utf-8") == "hello"
    assert len(run.tool_calls) == 2


def test_session_requires_endpoint():
    adapter = OpenAIAgentAdapter()
    try:
        adapter.initialise_session({"model": "m", "endpoint": "", "api_key": None})
    except ValueError:
        pass
    else:
        raise AssertionError("missing endpoint should be refused, not silently ignored")
