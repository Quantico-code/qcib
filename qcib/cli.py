"""The QCIB command-line interface."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from . import ADAPTER_CONTRACT_VERSION, __version__, SCORING_VERSION, TASK_SUITE_VERSION
from .adapters import available
from .benchmark.models import Suite
from .config import (
    CONTEXT_CHOICES,
    DEFAULT_CONFIG_PATH,
    RunConfig,
    load_config,
    save_config,
)
from .progress import RunProgress
from .runner import BenchmarkRunner
from .sandbox import docker_available
from .scoring.weights import CATEGORY_WEIGHTS, CATEGORY_DESCRIPTIONS
from .state import SESSIONS_ROOT, SessionState, find_session

app = typer.Typer(
    name="qcib",
    help="Quanti Code Intelligence Benchmark — evaluate AI coding models on real software-engineering work.",
    no_args_is_help=True,
    add_completion=False,
)
console = Console()
harness_app = typer.Typer(help="Inspect and test harness adapters.", no_args_is_help=True)
benchmark_app = typer.Typer(help="Inspect benchmark suites.", no_args_is_help=True)
app.add_typer(harness_app, name="harness")
app.add_typer(benchmark_app, name="benchmark")


# ── version ──────────────────────────────────────────────────────────

@app.command()
def version() -> None:
    """Show QCIB, scoring, task-suite and adapter-contract versions."""
    console.print(f"QCIB [bold]{__version__}[/bold]")
    console.print(f"scoring        {SCORING_VERSION}")
    console.print(f"task suite     {TASK_SUITE_VERSION}")
    console.print(f"adapter api    {ADAPTER_CONTRACT_VERSION}")
    console.print(f"sandbox        {'docker available' if docker_available() else 'docker NOT available — runs will refuse to execute'}")


# ── configure ────────────────────────────────────────────────────────

@app.command()
def configure(
    harness: Optional[str] = typer.Option(None, help="Harness adapter id (see `qcib harness list`)."),
    track: Optional[str] = typer.Option(None, help="Track: 'a' standardised, 'b' native harness."),
    model: Optional[str] = typer.Option(None, help="Model identifier the harness understands."),
    endpoint: Optional[str] = typer.Option(None, help="Base URL for HTTP/OpenAI-compatible harnesses."),
    api_key_env: Optional[str] = typer.Option(None, help="ENV VAR NAME holding the API key. The value is never stored."),
    context: Optional[str] = typer.Option(None, help=f"Context target: {', '.join(CONTEXT_CHOICES)}."),
    repetitions: Optional[int] = typer.Option(None, help="Runs per assignment (1–5)."),
    cli_command: Optional[str] = typer.Option(None, help="Track B: your agent command containing {prompt}."),
    output_dir: Optional[str] = typer.Option(None, help="Where reports are copied, in addition to ~/.qcib/sessions."),
) -> None:
    """Write non-secret configuration to ~/.qcib/config.yaml.

    API keys are never stored: set the environment variable named by
    api_key_env before running, e.g. `export OPENAI_API_KEY=...`.
    """
    config = load_config()
    updates = {
        "harness": harness,
        "track": track,
        "model": model,
        "endpoint": endpoint,
        "api_key_env": api_key_env,
        "context": context,
        "repetitions": repetitions,
        "cli_command": cli_command,
        "output_dir": output_dir,
    }
    for key, value in updates.items():
        if value is not None:
            setattr(config, key, value)
    try:
        config.model_validate(config.model_dump())
    except Exception as error:
        console.print(f"[red]Invalid configuration: {error}[/red]")
        raise typer.Exit(1)
    path = save_config(config)
    console.print(f"[green]Saved configuration to {path}[/green]")
    console.print(f"harness {config.harness} · track {config.track.upper()} · context {config.context} · repetitions {config.repetitions}")
    if config.harness in ("openai-agent", "http-chat"):
        console.print(f"API key is read from the environment variable [bold]{config.api_key_env}[/bold] at run time — QCIB never stores or prints it.")


# ── harness ──────────────────────────────────────────────────────────

@harness_app.command("list")
def harness_list() -> None:
    """List available harness adapters with honest capability notes."""
    table = Table(title="Harness adapters")
    table.add_column("id")
    table.add_column("name")
    table.add_column("track")
    table.add_column("capabilities")
    table.add_column("notes", max_width=44)
    for identifier, info in available().items():
        capabilities = "files" if info["file_edit"] else ""
        capabilities += "+terminal" if info["terminal"] else ""
        table.add_row(identifier, info["name"], info["track"].upper(), capabilities or "none", info["notes"] or "—")
    console.print(table)


@harness_app.command("test")
def harness_test(identifier: str = typer.Argument(..., help="Harness id, e.g. mock.")) -> None:
    """Check a harness's availability and capabilities without running a benchmark."""
    info = available().get(identifier)
    if not info:
        console.print(f"[red]Unknown harness '{identifier}'.[/red]")
        raise typer.Exit(1)
    console.print(f"[bold]{info['name']}[/bold] ({identifier}) · track {info['track'].upper()}")
    console.print(f"capabilities: files={info['file_edit']} terminal={info['terminal']}")
    if info["notes"]:
        console.print(f"notes: {info['notes']}")
    config = load_config()
    try:
        adapter = __import__("qcib.adapters", fromlist=["get"]).get(identifier)
        context = {
            "model": config.model,
            "endpoint": config.endpoint,
            "api_key": config.api_key(),
            "cli_command": config.cli_command,
        }
        adapter.initialise_session(context)
        console.print("[green]initialise_session: ok[/green]")
    except Exception as error:
        console.print(f"[yellow]initialise_session: {error}[/yellow]")
    console.print(f"sandbox: {'docker available' if docker_available() else 'docker NOT available'}")


# ── benchmark ────────────────────────────────────────────────────────

@benchmark_app.command("list")
def benchmark_list() -> None:
    """List the bundled assignment suite."""
    suite = Suite()
    table = Table(title=f"Task suite {TASK_SUITE_VERSION} (pilot)")
    table.add_column("assignment")
    table.add_column("title")
    table.add_column("difficulty")
    table.add_column("focus")
    for spec in suite.assignments:
        table.add_row(spec.assignment_id, spec.title, spec.difficulty, ", ".join(spec.category_focus))
    console.print(table)
    console.print("[dim]Pilot suite — not a statistically mature benchmark.[/dim]")


@app.command()
def weights() -> None:
    """Show the QCIB 1.0 category weights."""
    table = Table(title=f"Category weights ({SCORING_VERSION})")
    table.add_column("category")
    table.add_column("weight", justify="right")
    table.add_column("measures", max_width=60)
    for name, weight in CATEGORY_WEIGHTS.items():
        table.add_row(name, f"{weight}%", CATEGORY_DESCRIPTIONS.get(name, ""))
    console.print(table)
    console.print("Total: 100% — weights are versioned in qcib/scoring/weights.py and recorded in every report.")


# ── run / resume ─────────────────────────────────────────────────────

def _execute(session: SessionState) -> None:
    progress = RunProgress(session, console)
    progress.start()
    try:
        runner = BenchmarkRunner(load_config(), console)
        session = runner.run(session, progress)
    finally:
        progress.stop()
    print_terminal_report(session)


@app.command()
def run(
    harness: Optional[str] = typer.Option(None, help="Override the configured harness."),
    model: Optional[str] = typer.Option(None, help="Override the configured model."),
    endpoint: Optional[str] = typer.Option(None, help="Override the configured endpoint."),
    track: Optional[str] = typer.Option(None, help="Track 'a' (standardised) or 'b' (native)."),
    suite: Optional[str] = typer.Option(None, help="Task suite id (currently: pilot)."),
    context: Optional[str] = typer.Option(None, help=f"Context target: {', '.join(CONTEXT_CHOICES)}."),
    repetitions: Optional[int] = typer.Option(None, help="Runs per assignment (1–5)."),
    limit: Optional[int] = typer.Option(None, help="Run only the first N assignments (for smoke tests)."),
    submit: bool = typer.Option(False, "--submit", help="Opt in to submitting results when a submit endpoint is configured."),
) -> None:
    """Run the benchmark with the configured (or overridden) harness."""
    config = load_config()
    for key, value in {
        "harness": harness, "model": model, "endpoint": endpoint,
        "track": track, "suite": suite, "context": context, "repetitions": repetitions,
    }.items():
        if value is not None:
            setattr(config, key, value)
    if config.context not in CONTEXT_CHOICES:
        console.print(f"[red]context must be one of {CONTEXT_CHOICES}[/red]")
        raise typer.Exit(1)
    if config.submit_endpoint and submit:
        config.submit_endpoint = config.submit_endpoint

    runner = BenchmarkRunner(config, console)
    session = runner.new_session()
    if limit:
        session.assignments = session.assignments[:limit]
        session.save()
    print_banner_and_go(session)
    _execute(session)
    if submit:
        _maybe_submit(session)


@app.command()
def resume(
    session_prefix: str = typer.Argument(..., help="Session id or unique prefix."),
) -> None:
    """Resume an interrupted run. Completed assignments are never redone."""
    try:
        session = find_session(session_prefix)
    except KeyError as error:
        console.print(f"[red]{error}[/red]")
        raise typer.Exit(1)
    console.print(f"[bold]Resuming {session.session_id}[/bold]")
    _execute(session)


def _maybe_submit(session: SessionState) -> None:
    from .submission import confirm_and_submit

    if not session.submit_endpoint:
        console.print("[dim]No submit endpoint configured — results stay local.[/dim]")
        return
    confirm_and_submit(session, session.submit_endpoint, console)


def print_banner_and_go(session: SessionState) -> None:
    RunProgress(session, console).header()  # render once for the record
    console.print(RunProgress(session).header())


# ── results / report ────────────────────────────────────────────────

@app.command("results")
def results(
    session: Optional[str] = typer.Argument(None, help="Session id or prefix. Omit to list all sessions."),
    json_output: bool = typer.Option(False, "--json", help="Print the full JSON report."),
) -> None:
    """List sessions, or show one session's results."""
    if session is None:
        ids = SessionState.list_sessions()
        if not ids:
            console.print("No sessions yet. Run `qcib run` to start one.")
            return
        table = Table(title="Sessions")
        table.add_column("session")
        table.add_column("path")
        for identifier in ids:
            table.add_row(identifier, str(SESSIONS_ROOT / identifier))
        console.print(table)
        return
    try:
        found = find_session(session)
    except KeyError as error:
        console.print(f"[red]{error}[/red]")
        raise typer.Exit(1)
    if json_output:
        from .reporting import build_report
        import json as json_module

        console.print_json(json_module.dumps(build_report(found)))
    else:
        print_terminal_report(found)


@app.command()
def report(
    sessions: list[str] = typer.Argument(..., help="One session id (single report) or two (comparison)."),
    out: Optional[Path] = typer.Option(None, "--out", help="Directory for generated reports."),
) -> None:
    """Generate HTML/JSON reports, or compare two sessions."""
    from .reporting import print_comparison, print_terminal_report, write_html, write_json

    resolved = []
    for prefix in sessions:
        try:
            resolved.append(find_session(prefix))
        except KeyError as error:
            console.print(f"[red]{error}[/red]")
            raise typer.Exit(1)
    if len(resolved) == 1:
        found = resolved[0]
        directory = Path(out) if out else found.reports_dir()
        json_path = write_json(found, directory)
        html_path = write_html(found, directory)
        print_terminal_report(found)
        console.print(f"\nJSON report:  [bold]{json_path}[/bold]")
        console.print(f"HTML report:  [bold]{html_path}[/bold]")
        if found.harness == "mock":
            console.print("[yellow]Session used the mock self-test harness — reports are labelled accordingly.[/yellow]")
    else:
        print_comparison(resolved, console)
        if out:
            for found in resolved:
                write_json(found, Path(out))
                write_html(found, Path(out))
            console.print(f"Reports written to {Path(out).resolve()}")


# ── validate ─────────────────────────────────────────────────────────

@app.command()
def validate(
    path: Path = typer.Argument(..., help="An assignment directory (task.yaml + rubric.yaml + repository/ + hidden_tests/)."),
) -> None:
    """Validate a custom assignment directory without running it."""
    from .benchmark.models import AssignmentSpec, Rubric

    errors: list[str] = []
    task_path = path / "task.yaml"
    rubric_path = path / "rubric.yaml"
    if not task_path.exists():
        errors.append("missing task.yaml")
    if not rubric_path.exists():
        errors.append("missing rubric.yaml")
    if not (path / "repository").is_dir():
        errors.append("missing repository/ directory")
    if not (path / "hidden_tests").is_dir():
        errors.append("missing hidden_tests/ directory")
    if not errors:
        try:
            spec = AssignmentSpec.model_validate(yaml_read(task_path))
            rubric = Rubric.model_validate(yaml_read(rubric_path))
            if rubric.assignment_id != spec.assignment_id:
                errors.append("rubric.assignment_id does not match task.assignment_id")
            for criterion in rubric.criteria:
                if not (path / "hidden_tests" / criterion.hidden_test).exists():
                    errors.append(f"criterion '{criterion.name}' references missing hidden test {criterion.hidden_test}")
            console.print(f"[green]{spec.assignment_id}: valid[/green] · {len(rubric.criteria)} criteria")
        except Exception as error:
            errors.append(f"invalid structure: {error}")
    if errors:
        for error in errors:
            console.print(f"[red]{error}[/red]")
        raise typer.Exit(1)


def yaml_read(path: Path) -> dict:
    import yaml

    return yaml.safe_load(path.read_text(encoding="utf-8"))


# ── submit ───────────────────────────────────────────────────────────

@app.command()
def submit(
    session_prefix: str = typer.Argument(...),
    endpoint: Optional[str] = typer.Option(None, help="Override the configured submission endpoint."),
) -> None:
    """Opt in to submitting one session's results to the QCIB leaderboard pipeline."""
    from .submission import confirm_and_submit

    try:
        session = find_session(session_prefix)
    except KeyError as error:
        console.print(f"[red]{error}[/red]")
        raise typer.Exit(1)
    target = endpoint or session.submit_endpoint
    if not target:
        console.print("[red]No submission endpoint configured. Set submit_endpoint in the configuration.[/red]")
        raise typer.Exit(1)
    confirm_and_submit(session, target, console)


if __name__ == "__main__":
    app()
