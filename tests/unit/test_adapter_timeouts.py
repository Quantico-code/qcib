"""The 30-minute assignment limit is enforced by the Track A adapters."""

from __future__ import annotations

from pathlib import Path

from qcib.adapters.http_chat import HTTPChatAdapter
from qcib.adapters.openai_agent import OpenAIAgentAdapter


def test_http_chat_request_timeout_is_capped_by_assignment_limit(monkeypatch):
    captured: dict = {}

    def fake_post(url, **kwargs):
        captured.update(kwargs)
        raise RuntimeError("stop before network")

    monkeypatch.setattr("qcib.adapters.http_chat.httpx.post", fake_post)
    adapter = HTTPChatAdapter()
    adapter.initialise_session({"model": "m", "endpoint": "http://example.invalid/v1", "assignment_timeout": 1800})
    run = adapter.submit_assignment(
        {"assignment_id": "x", "description": "d", "deliverables_text": "", "assignment_timeout": 120},
        Path("."),
        lambda request: None,
    )

    assert captured["timeout"] == 120.0
    assert "endpoint error" in run.metadata["error"]


def test_openai_agent_stops_when_assignment_limit_is_reached(monkeypatch):
    def fail_post(*args, **kwargs):
        raise AssertionError("httpx.post must not run after the assignment limit")

    monkeypatch.setattr("qcib.adapters.openai_agent.httpx.post", fail_post)
    ticks = iter([1000.0, 2801.0])  # first call sets the deadline; second is past it
    monkeypatch.setattr("qcib.adapters.openai_agent.time.monotonic", lambda: next(ticks))

    adapter = OpenAIAgentAdapter()
    adapter.initialise_session({"model": "m", "endpoint": "http://example.invalid/v1", "exec_timeout": 600})
    run = adapter.submit_assignment(
        {
            "assignment_id": "x",
            "description": "d",
            "deliverables_text": "",
            "context_dossier": "",
            "assignment_timeout": 1800,
        },
        Path("."),
        lambda request: None,
    )

    assert "assignment limit" in run.metadata["error"]
    assert "1800" in run.metadata["error"]
