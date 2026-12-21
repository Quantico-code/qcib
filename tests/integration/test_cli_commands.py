"""CLI smoke tests that do not need Docker.

These cover the run → results → report command path that the Docker-only
end-to-end tests cannot reach on hosts without Docker.
"""

from __future__ import annotations

import pytest
from typer.testing import CliRunner

from qcib import __version__
from qcib.cli import app
from qcib.reporting import build_report
from qcib.state import AssignmentState, SessionState

runner = CliRunner()


@pytest.fixture()
def isolated_sessions(tmp_path, monkeypatch):
    root = tmp_path / "sessions"
    root.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr("qcib.state.SESSIONS_ROOT", root)
    monkeypatch.setattr("qcib.cli.SESSIONS_ROOT", root)
    monkeypatch.setenv("HOME", str(tmp_path))
    return root


def _make_session(session_id: str = "QCIB-TEST", harness: str = "mock") -> SessionState:
    return SessionState(
        session_id=session_id,
        qcib_version=__version__,
        scoring_version="scoring-1.0",
        task_suite_version="pilot-1",
        harness=harness,
        harness_version="0.1.0",
        track="a",
        model="",
        assignments=[
            AssignmentState(assignment_id="unfamiliar-feature", status="failed", error="simulated"),
            AssignmentState(assignment_id="multi-stage-debugging", status="waiting"),
        ],
    )


def test_run_command_prints_report(isolated_sessions, monkeypatch):
    # Skip the adapter/sandbox work; this test checks the CLI reporting path.
    monkeypatch.setattr("qcib.cli.BenchmarkRunner.run", lambda self, session, progress=None: session)

    result = runner.invoke(app, ["run", "--harness", "mock"])

    assert result.exit_code == 0, result.output
    assert "QCIB report" in result.output
    assert "Overall score" in result.output
    # The banner is rendered once by the live progress view.
    assert result.output.count("QUANTI CODE INTELLIGENCE BENCHMARK") == 1


def test_results_and_report_commands(isolated_sessions, tmp_path):
    session = _make_session()
    session.save()

    results = runner.invoke(app, ["results", session.session_id])
    assert results.exit_code == 0, results.output
    assert "QCIB report" in results.output
    assert "unfamiliar-feature" in results.output

    results_json = runner.invoke(app, ["results", session.session_id, "--json"])
    assert results_json.exit_code == 0, results_json.output
    assert f'"session_id": "{session.session_id}"' in results_json.output

    out_dir = tmp_path / "reports"
    report = runner.invoke(app, ["report", session.session_id, "--out", str(out_dir)])
    assert report.exit_code == 0, report.output
    assert (out_dir / f"{session.session_id}-report.json").exists()
    assert (out_dir / f"{session.session_id}-report.html").exists()
    assert "JSON report" in report.output


def test_report_records_harness_version_and_configuration(isolated_sessions):
    session = _make_session(harness="openai-agent")
    report = build_report(session)

    assert report["harness_version"] == "0.1.0"
    assert report["configuration"]["context"] == "default"
    assert report["configuration"]["repetitions"] == 1
    assert report["configuration"]["assignment_timeout"] == 1800
    assert report["configuration"]["exec_timeout"] == 600
    assert report["configuration"]["memory_limit"] == "1g"
    assert report["configuration"]["cpu_limit"] == "1.0"
