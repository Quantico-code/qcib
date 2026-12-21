"""End-to-end integration test: the full pipeline with the mock harness and
the Docker sandbox. This validates workspace handling, hidden-test isolation,
scoring and reports — it is a plumbing check, not a model evaluation."""

from __future__ import annotations

from pathlib import Path

import pytest

from qcib.config import RunConfig
from qcib.progress import RunProgress
from qcib.reporting import build_report, write_html, write_json
from qcib.runner import BenchmarkRunner
from qcib.sandbox import docker_available
from qcib.state import SessionState

docker = pytest.mark.skipif(not docker_available(), reason="Docker is not available on this host")


@docker
def test_full_pilot_run_with_mock_harness(tmp_path, monkeypatch):
    monkeypatch.setenv("QCIB_SESSIONS_ROOT", str(tmp_path / "sessions"))
    import qcib.state as state_module

    monkeypatch.setattr(state_module, "SESSIONS_ROOT", tmp_path / "sessions")

    config = RunConfig(harness="mock", suite="pilot", repetitions=1, context="default")
    runner = BenchmarkRunner(config)
    session = runner.new_session()
    assert len(session.assignments) == 3

    progress = RunProgress(session, None)
    progress.start()
    try:
        session = runner.run(session, progress)
    finally:
        progress.stop()

    assert session.session_id.startswith("QCIB-")
    assert all(a.status == "completed" for a in session.assignments), [
        (a.assignment_id, a.status, a.error) for a in session.assignments
    ]

    # Every assignment scored 100 with the reference solution applied.
    for assignment in session.assignments:
        evidence = [
            (e["hidden_test"], e["score"], e["raw"], (e.get("output_tail") or "")[-600:])
            for e in (assignment.result.get("evidence") or [])
        ]
        assert assignment.result["overall"] == 100.0, (
            f"{assignment.assignment_id}: {assignment.error}\n"
            f"evidence: {evidence}\n"
            f"result: {assignment.result}\n"
        )

    report = build_report(session)
    assert report["overall"] == 100.0
    assert report["is_mock_session"] is True
    assert report["hidden_tests"]["total"] > 0
    assert report["hidden_tests"]["passed"] == report["hidden_tests"]["total"]


@docker
def test_hidden_tests_never_enter_the_workspace(tmp_path, monkeypatch):
    monkeypatch.setattr("qcib.state.SESSIONS_ROOT", tmp_path / "sessions")
    config = RunConfig(harness="mock", suite="pilot", repetitions=1)
    runner = BenchmarkRunner(config)
    session = runner.new_session()
    session = runner.run(session)

    for assignment in session.assignments:
        _, _, _, hidden_dir = runner.suite.get(assignment.assignment_id)
        workspace = session.workspace(assignment.assignment_id, assignment.repetition)
        # Hidden tests live outside the workspace, and their content is not
        # duplicated into it by any runner step.
        assert not (workspace / "tests-hidden").exists()
        for test_file in hidden_dir.glob("*.py"):
            assert not (workspace / test_file.name).exists(), test_file.name


@docker
def test_reports_are_generated_and_labelled(tmp_path, monkeypatch):
    monkeypatch.setattr("qcib.state.SESSIONS_ROOT", tmp_path / "sessions")
    config = RunConfig(harness="mock", suite="pilot", repetitions=1)
    runner = BenchmarkRunner(config)
    session = runner.run(runner.new_session())

    json_path = write_json(session, session.reports_dir(tmp_path / "sessions"))
    html_path = write_html(session, session.reports_dir(tmp_path / "sessions"))
    assert json_path.exists()
    assert html_path.exists()

    json_text = json_path.read_text(encoding="utf-8")
    assert "pilot suite" in json_text
    assert "Mock" in json_text or "mock" in json_text

    html_text = html_path.read_text(encoding="utf-8")
    assert "Mock self-test session" in html_text
    assert html_path.stat().st_size > 2000
