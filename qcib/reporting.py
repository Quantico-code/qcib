"""Report generation: terminal summary, JSON, and a self-contained HTML report.

Reports always carry their status honestly: a mock-harness session is labelled
a plumbing check, a pilot suite is labelled non-definitive, and unavailable
metrics are marked "unavailable" rather than invented.
"""

from __future__ import annotations

import html as html_module
import json
import time
from pathlib import Path
from typing import Any

from .state import SessionState


def build_report(session: SessionState) -> dict[str, Any]:
    """The canonical JSON report for a session."""
    attempts = [a for a in session.assignments if a.result]
    category_scores: dict[str, list[float]] = {}
    for attempt in attempts:
        for category in attempt.result.get("categories", []):
            category_scores.setdefault(category["category"], []).append(category["score"])
    averaged = {
        name: round(sum(values) / len(values), 1)
        for name, values in sorted(category_scores.items())
    }
    weights = attempts[0].result.get("weights", {}) if attempts else {}
    overall = round(
        sum(weights.get(name, 0) * score for name, score in averaged.items())
        / max(1, sum(weights.get(name, 0) for name in averaged)),
        1,
    ) if attempts and averaged else None

    completed = sum(1 for a in session.assignments if a.status == "completed")
    hidden_test_total = 0
    hidden_test_passed = 0
    for attempt in attempts:
        for evidence in attempt.result.get("evidence", []):
            raw = evidence.get("raw", {})
            hidden_test_total += raw.get("passed", 0) + raw.get("failed", 0) + raw.get("errors", 0)
            hidden_test_passed += raw.get("passed", 0)

    tokens_note = "unavailable"
    return {
        "session_id": session.session_id,
        "qcib_version": session.qcib_version,
        "scoring_version": session.scoring_version,
        "task_suite_version": session.task_suite_version,
        "harness": session.harness,
        "harness_version": session.harness_version,
        "track": session.track,
        "model": session.model or "(harness default)",
        "endpoint": session.endpoint,
        "context": session.context,
        "repetitions": session.repetitions,
        "configuration": {
            "context": session.context,
            "repetitions": session.repetitions,
            "exec_timeout": session.exec_timeout,
            "assignment_timeout": session.assignment_timeout,
            "memory_limit": session.memory_limit,
            "cpu_limit": session.cpu_limit,
        },
        "status": "complete" if completed == len(session.assignments) and completed else "partial",
        "overall": overall,
        "categories": [
            {"category": name, "score": score, "weight": weights.get(name, 0)}
            for name, score in averaged.items()
        ],
        "assignments": [
            {
                "assignment_id": a.assignment_id,
                "repetition": a.repetition,
                "status": a.status,
                "overall": (a.result or {}).get("overall"),
                "error": a.error,
            }
            for a in session.assignments
        ],
        "assignment_details": [a.result for a in attempts],
        "hidden_tests": {"passed": hidden_test_passed, "total": hidden_test_total},
        "efficiency": {
            "token_usage": tokens_note,
            "runtime_seconds": _runtime(session),
            "note": "token and cost metrics are reported by harnesses that expose them; QCIB marks them unavailable otherwise",
        },
        "is_mock_session": session.harness == "mock",
        "suite_label": "pilot suite — not a statistically mature benchmark; results are not definitive rankings",
    }


def _runtime(session: SessionState) -> float:
    started = [a.started_at for a in session.assignments if a.started_at]
    finished = [a.finished_at for a in session.assignments if a.finished_at]
    if not started or not finished:
        return 0.0
    return round(max(finished) - min(started), 1)


def write_json(session: SessionState, directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{session.session_id}-report.json"
    path.write_text(json.dumps(build_report(session), indent=2), encoding="utf-8")
    return path


# ── terminal ─────────────────────────────────────────────────────────

def print_terminal_report(session: SessionState, console) -> None:
    report = build_report(session)
    console.print(f"[bold]QCIB report — {session.session_id}[/bold]")
    harness_label = f"{session.harness} v{session.harness_version}" if session.harness_version else session.harness
    console.print(f"Model: {report['model']}   Harness: {harness_label} (track {session.track.upper()})")
    console.print(f"Suite: {session.task_suite_version}   Context: {session.context}")
    overall = report["overall"]
    console.print(f"\nOverall score: [bold cyan]{overall if overall is not None else '—'}[/bold cyan] / 100")
    for category in report["categories"]:
        console.print(f"  {category['category']:<28} {category['score']:>5} / 100  (weight {category['weight']}%)")
    for assignment in report["assignments"]:
        console.print(
            f"  {assignment['assignment_id']} (r{assignment['repetition']}): {assignment['status']}"
            + (f" · {assignment['overall']}/100" if assignment["overall"] is not None else "")
        )
    console.print(f"\nHidden tests: {report['hidden_tests']['passed']}/{report['hidden_tests']['total']} passed")
    if report["is_mock_session"]:
        console.print("[yellow]Mock self-test session — not a model evaluation.[/yellow]")
    console.print(f"[dim]{report['suite_label']}[/dim]")


# ── HTML ─────────────────────────────────────────────────────────────

_HTML_TEMPLATE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>QCIB report — {session_id}</title>
<style>
body{{margin:0;background:#050a26;color:#eef2ff;font:15px/1.6 -apple-system,'Segoe UI',Roboto,sans-serif}}
main{{max-width:900px;margin:0 auto;padding:48px 24px}}
h1{{font-size:2rem;letter-spacing:-.02em}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin:28px 0}}
.cell{{border:1px solid rgba(255,255,255,.14);border-radius:14px;padding:18px;background:rgba(255,255,255,.03)}}
.cell b{{display:block;font-size:1.9rem;color:#3ef0c0}}
.cell span{{color:rgba(238,242,255,.65);font-size:.8rem}}
.bar{{height:10px;border-radius:6px;background:linear-gradient(90deg,#1fe8c6,#25c2f4,#2f6ff6)}}
.track{{height:10px;border-radius:6px;background:rgba(255,255,255,.09);margin:6px 0 14px;overflow:hidden}}
table{{width:100%;border-collapse:collapse;font-size:.9rem}}
th,td{{text-align:left;padding:9px 10px;border-bottom:1px solid rgba(255,255,255,.09)}}
th{{font-size:.64rem;letter-spacing:.14em;text-transform:uppercase;color:rgba(238,242,255,.5)}}
.note{{border-left:2px solid #ffb454;padding:10px 16px;background:rgba(255,180,84,.06);border-radius:0 8px 8px 0;font-size:.85rem;color:rgba(238,242,255,.75);margin:22px 0}}
code{{font-family:ui-monospace,Menlo,monospace;font-size:.85em}}
footer{{margin-top:40px;color:rgba(238,242,255,.45);font-size:.78rem}}
</style></head><body><main>
<h1>QCIB report — {session_id}</h1>
<p>{model} · harness {harness} v{harness_version} (track {track}) · suite {suite} · context {context} · repetitions {repetitions}</p>
<div class="grid">
  <div class="cell"><b>{overall}</b><span>Overall score / 100</span></div>
  <div class="cell"><b>{completed}/{total}</b><span>Assignments completed</span></div>
  <div class="cell"><b>{hidden_passed}/{hidden_total}</b><span>Hidden tests passed</span></div>
  <div class="cell"><b>{runtime}s</b><span>Runtime</span></div>
</div>
<h2>Category breakdown</h2>
{category_rows}
<h2>Assignments</h2>
<table><tr><th>Assignment</th><th>Rep.</th><th>Status</th><th>Score</th></tr>{assignment_rows}</table>
<div class="note"><b>{status_note}</b><br>{suite_label}<br>Token usage: {tokens}. Hidden tests run sandboxed, outside the agent's workspace.</div>
<footer>QCIB {qcib_version} · scoring {scoring_version} · suite {suite} · generated {generated}</footer>
</main></body></html>
"""


def write_html(session: SessionState, directory: Path) -> Path:
    report = build_report(session)
    directory.mkdir(parents=True, exist_ok=True)
    category_rows = ""
    for category in report["categories"]:
        escaped = html_module.escape(category["category"])
        width = max(2, int(category["score"]))
        category_rows += (
            f"<tr><td>{escaped} <span style='color:rgba(238,242,255,.5)'>({category['weight']}%)</span></td>"
            f"<td style='width:40%'><div class='track'><div class='bar' style='width:{width}%'></div></div></td>"
            f"<td>{category['score']}</td></tr>"
        )
    assignment_rows = ""
    for assignment in report["assignments"]:
        assignment_rows += (
            f"<tr><td>{html_module.escape(assignment['assignment_id'])}</td>"
            f"<td>{assignment['repetition']}</td><td>{assignment['status']}</td>"
            f"<td>{assignment['overall'] if assignment['overall'] is not None else '—'}</td></tr>"
        )
    status_note = "Mock self-test session — plumbing check, not a model evaluation." if report["is_mock_session"] else ""
    completed_count = sum(1 for a in report["assignments"] if a["status"] == "completed")
    text = _HTML_TEMPLATE.format(
        session_id=html_module.escape(session.session_id),
        model=html_module.escape(report["model"]),
        harness=html_module.escape(session.harness),
        harness_version=html_module.escape(session.harness_version),
        track=html_module.escape(session.track.upper()),
        suite=html_module.escape(session.task_suite_version),
        context=html_module.escape(session.context),
        repetitions=session.repetitions,
        overall=report["overall"] if report["overall"] is not None else "—",
        completed=completed_count,
        total=len(report["assignments"]),
        hidden_passed=report["hidden_tests"]["passed"],
        hidden_total=report["hidden_tests"]["total"],
        runtime=report["efficiency"]["runtime_seconds"],
        category_rows=category_rows,
        assignment_rows=assignment_rows,
        status_note=status_note,
        suite_label=html_module.escape(report["suite_label"]),
        tokens=report["efficiency"]["token_usage"],
        qcib_version=html_module.escape(session.qcib_version),
        scoring_version=html_module.escape(session.scoring_version),
        generated=time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()),
    )
    path = directory / f"{session.session_id}-report.html"
    path.write_text(text, encoding="utf-8")
    return path


# ── comparison ───────────────────────────────────────────────────────

def print_comparison(sessions: list[SessionState], console) -> None:
    table_rows: list[tuple[str, dict[str, Any]]] = []
    for session in sessions:
        report = build_report(session)
        categories = {c["category"]: c["score"] for c in report["categories"]}
        table_rows.append((session.session_id, {"overall": report["overall"], **categories}))
    all_categories = sorted({k for _, row in table_rows for k in row if k != "overall"})
    console.print("[bold]Session comparison[/bold]")
    header = f"{'session':<16}{'overall':>9}" + "".join(f"{c[:14]:>16}" for c in all_categories)
    console.print(header)
    for session_id, row in table_rows:
        line = f"{session_id:<16}{str(row.get('overall') or '—'):>9}"
        for category in all_categories:
            line += f"{str(row.get(category, '—')):>16}"
        console.print(line)
    console.print("[dim]Pilot-suite comparisons are directional only — not validated rankings.[/dim]")
