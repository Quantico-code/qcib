"""Live terminal progress, driven by real completion state — never by elapsed time."""

from __future__ import annotations

import time
from typing import Optional

from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .state import SessionState

_STATUS_STYLES = {
    "waiting": "dim",
    "running": "cyan",
    "completed": "green",
    "failed": "red",
}


class RunProgress:
    """Renders live session progress. Progress percentages come from completed
    assignments and evaluation stages only."""

    def __init__(self, session: SessionState, console: Optional[Console] = None):
        self.session = session
        self.console = console or Console()
        self._live: Optional[Live] = None
        self._stage: str = ""
        self._start = time.time()

    # ── rendering ────────────────────────────────────────────────────

    def header(self) -> Panel:
        s = self.session
        lines = Text()
        lines.append("QUANTI CODE INTELLIGENCE BENCHMARK\n", style="bold")
        lines.append(f"QCIB {s.qcib_version}\n", style="dim")
        lines.append(f"Model:   {s.model or '(harness default)'}\n")
        lines.append(f"Harness: {s.harness} · track {s.track.upper()}\n")
        lines.append(f"Suite:   {s.task_suite_version} · context {s.context}\n")
        lines.append(f"Session: {s.session_id}", style="cyan")
        return Panel(lines, border_style="cyan")

    def body(self) -> Table:
        table = Table(show_header=False, box=None, padding=(0, 2))
        table.add_column(justify="left")
        total = len(self.session.assignments) or 1
        done = sum(1 for a in self.session.assignments if a.status in ("completed", "failed"))
        table.add_row("")  # spacer row keeps heights stable between renders
        for a in self.session.assignments:
            style = _STATUS_STYLES.get(a.status, "white")
            row = Text()
            row.append(f"[{done_marker(a.status)}] ", style=style)
            row.append(f"{a.assignment_id}  ")
            if a.status == "completed":
                score = a.result.get("overall")
                row.append(f"COMPLETED · score {score}/100" if score is not None else "COMPLETED", style="green")
            elif a.status == "failed":
                row.append(f"FAILED · {a.error or 'unknown error'}", style="red")
            elif a.status == "running":
                row.append(f"RUNNING · {self._stage}", style="cyan")
            else:
                row.append("WAITING", style="dim")
            table.add_row(row)
        percent = int(100 * done / total)
        elapsed = _fmt(time.time() - self._start)
        table.add_row("")
        table.add_row(Text(f"Progress: {percent}%   Elapsed: {elapsed}", style="bold"))
        return table

    # ── lifecycle ────────────────────────────────────────────────────

    def start(self) -> None:
        self._start = time.time()
        self._live = Live(self._render(), console=self.console, refresh_per_second=2)
        self._live.start()

    def update(self, stage: str = "") -> None:
        self._stage = stage
        if self._live:
            self._live.update(self._render())

    def stop(self) -> None:
        if self._live:
            self._live.update(self._render())
            self._live.stop()
            self._live = None

    def _render(self):
        from rich.columns import Columns

        return Columns([self.header(), self.body()], expand=False)


def done_marker(status: str) -> str:
    return {"waiting": " ", "running": "▸", "completed": "✓", "failed": "✗"}.get(status, " ")


def _fmt(seconds: float) -> str:
    seconds = int(seconds)
    return f"{seconds // 3600:02d}:{(seconds % 3600) // 60:02d}:{seconds % 60:02d}"


def print_banner(session: SessionState) -> None:
    console = Console()
    console.print(RunProgress(session).header())
