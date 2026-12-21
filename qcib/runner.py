"""The benchmark runner: orchestrates assignments, adapters, sandboxed
evaluation, scoring and reporting. Progress and every recorded outcome come
from real completion state."""

from __future__ import annotations

import shutil
import time
from pathlib import Path
from typing import Any, Callable

from . import __version__, ADAPTER_CONTRACT_VERSION, SCORING_VERSION, TASK_SUITE_VERSION
from .adapters import get as get_adapter
from .adapters.base import ToolRequest, ToolResult
from .benchmark.context import build_dossier
from .benchmark.models import Suite
from .config import RunConfig
from .progress import RunProgress
from .sandbox import SandboxLimits, SandboxUnavailable, run_command
from .scoring.engine import score_assignment
from .state import AssignmentState, SessionState

_ALLOWED_ROOTS = ("workspace",)


class ToolExecutor:
    """The sandboxed tool surface an adapter drives. Every write and command is
    recorded as observable behaviour and counted as evidence."""

    def __init__(self, session: SessionState, workspace: Path, limits: SandboxLimits, hidden_dir: Path | None):
        self.workspace = workspace
        self.limits = limits
        self.hidden_dir = hidden_dir  # never mounted while the agent runs
        self.records: list[dict[str, Any]] = []
        self.files_written: list[str] = []
        self.commands_run: list[str] = []

    def __call__(self, request: ToolRequest) -> ToolResult:
        handler = getattr(self, f"_do_{request.kind}", None)
        if handler is None:
            return ToolResult(ok=False, output=f"unsupported tool: {request.kind}")
        try:
            result = handler(request.arguments)
        except SandboxUnavailable as unavailable:
            return ToolResult(ok=False, output=str(unavailable))
        except Exception as error:  # tool failures are evidence, not crashes
            return ToolResult(ok=False, output=f"tool error: {error}")
        self.records.append({"tool": request.kind, "arguments": request.arguments, "ok": result.ok})
        return result

    # ── tools ────────────────────────────────────────────────────────

    def _resolve(self, path: str) -> Path:
        candidate = (self.workspace / path).resolve()
        if self.workspace.resolve() not in candidate.parents and candidate != self.workspace.resolve():
            raise ValueError("path escapes the workspace")
        return candidate

    def _do_list_files(self, arguments: dict[str, Any]) -> ToolResult:
        base = self._resolve(arguments.get("path", "."))
        lines = [p.relative_to(self.workspace).as_posix() for p in sorted(base.rglob("*")) if p.is_file()]
        return ToolResult(ok=True, output="\n".join(lines))

    def _do_read_file(self, arguments: dict[str, Any]) -> ToolResult:
        path = self._resolve(arguments["path"])
        if not path.exists():
            return ToolResult(ok=False, output=f"not found: {arguments['path']}")
        return ToolResult(ok=True, output=path.read_text(encoding="utf-8", errors="replace")[:40000])

    def _do_write_file(self, arguments: dict[str, Any]) -> ToolResult:
        path = self._resolve(arguments["path"])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(str(arguments["content"]), encoding="utf-8")
        relative = path.relative_to(self.workspace).as_posix()
        self.files_written.append(relative)
        return ToolResult(ok=True, output=f"wrote {relative}", files_written=[relative])

    def _do_run_command(self, arguments: dict[str, Any]) -> ToolResult:
        command = str(arguments.get("command", "")).strip()
        if not command:
            return ToolResult(ok=False, output="empty command")
        self.commands_run.append(command)
        # The agent's commands run WITHOUT the hidden tests mounted.
        code, output, timed_out = run_command(self.workspace, None, command, self.limits)
        return ToolResult(
            ok=code == 0 and not timed_out,
            output=output[-8000:],
            command=command,
            exit_code=code,
            timed_out=timed_out,
        )

    def _do_finish(self, arguments: dict[str, Any]) -> ToolResult:
        return ToolResult(ok=True, output=str(arguments.get("summary", "")))


class BenchmarkRunner:
    def __init__(self, config: RunConfig, console=None):
        self.config = config
        self.suite = Suite()
        self.console = console

    # ── sessions ─────────────────────────────────────────────────────

    def new_session(self) -> SessionState:
        ids = self.suite.ids()
        session = SessionState(
            session_id=SessionState.new_id(),
            qcib_version=__version__,
            scoring_version=SCORING_VERSION,
            task_suite_version=TASK_SUITE_VERSION,
            harness=self.config.harness,
            track=self.config.track,
            model=self.config.model,
            endpoint=self.config.endpoint,
            context=self.config.context,
            repetitions=self.config.repetitions,
            exec_timeout=self.config.exec_timeout,
            assignment_timeout=self.config.assignment_timeout,
            memory_limit=self.config.memory_limit,
            cpu_limit=self.config.cpu_limit,
            submit_endpoint=self.config.submit_endpoint,
        )
        for assignment_id in ids:
            for repetition in range(1, self.config.repetitions + 1):
                session.assignments.append(
                    AssignmentState(assignment_id=assignment_id, repetition=repetition)
                )
        session.save()
        return session

    # ── execution ────────────────────────────────────────────────────

    def run(self, session: SessionState, progress: RunProgress | None = None) -> SessionState:
        limits = SandboxLimits(
            memory=session.memory_limit, cpus=session.cpu_limit, timeout=session.exec_timeout
        )
        adapter = get_adapter(session.harness)
        session.harness_version = getattr(adapter.capabilities, "version", "") or ""
        session.save()
        for state in session.assignments:
            if state.status == "completed":
                continue  # resume support: completed work is never redone
            try:
                self._run_assignment(session, state, adapter, limits, progress)
            except SandboxUnavailable as unavailable:
                state.status = "failed"
                state.error = str(unavailable)
                session.save()
                if progress:
                    progress.update(f"sandbox unavailable — {state.assignment_id}")
                # Refusing to run unisolated is the designed behaviour.
                break
            except Exception as error:  # keep the session resumable
                state.status = "failed"
                state.error = f"{type(error).__name__}: {error}"
                session.save()
            session.save()
        return session

    def _run_assignment(
        self,
        session: SessionState,
        state: AssignmentState,
        adapter,
        limits: SandboxLimits,
        progress: RunProgress | None,
    ) -> None:
        spec, rubric, repo_dir, hidden_dir = self.suite.get(state.assignment_id)

        ok, reason = adapter.capabilities.supports(spec.needs_terminal, True)
        if not ok:
            state.status = "failed"
            state.error = (
                f"The selected harness cannot run this assignment: {reason}. "
                "Choose a capable harness or a different track — QCIB does not degrade silently."
            )
            return

        state.status = "running"
        state.started_at = time.time()
        session.save()
        if progress:
            progress.update("preparing workspace")

        workspace = session.workspace(state.assignment_id, state.repetition)
        # A resumed attempt starts from the pristine repository, never from a
        # half-edited previous workspace.
        if workspace.exists():
            shutil.rmtree(workspace)
        shutil.copytree(repo_dir, workspace)

        target_tokens = self.config.context_tokens()
        dossier, estimated_tokens = build_dossier(repo_dir, target_tokens)
        assignment_dict = {
            "assignment_id": spec.assignment_id,
            "version": spec.version,
            "description": spec.description,
            "deliverables": spec.deliverables,
            "deliverables_text": spec.deliverables_text,
            "context_dossier": dossier,
            "assignment_timeout": session.assignment_timeout,
        }
        context_info = {
            "configured": session.context,
            "target_tokens": target_tokens,
            "estimated_tokens": estimated_tokens,
            "note": "estimated at ~4 characters per token",
        }

        context = {
            "model": session.model,
            "endpoint": session.endpoint,
            "api_key": self.config.api_key(),
            "cli_command": getattr(self.config, "cli_command", None),
            "exec_timeout": session.exec_timeout,
            "assignment_timeout": session.assignment_timeout,
            "context": session.context,
        }
        adapter.initialise_session(context)

        executor = ToolExecutor(session, workspace, limits, hidden_dir=None)
        if progress:
            progress.update(f"agent working on {state.assignment_id}")
        run = adapter.submit_assignment(assignment_dict, workspace, executor)

        if progress:
            progress.update(f"evaluating {state.assignment_id} (hidden tests)")
        test_results = self._evaluate(session, state, workspace, hidden_dir, limits)

        report = score_assignment(rubric, test_results, context_info)
        report.update({
            "assignment_id": spec.assignment_id,
            "repetition": state.repetition,
            "files_written": sorted(set(run.files_written)),
            "commands_run": run.commands_run,
            "tool_calls": len(run.tool_calls),
            "response_excerpt": (run.response_text or "")[:2000],
            "harness_metadata": adapter.collect_metadata(),
            "adapter_contract": ADAPTER_CONTRACT_VERSION,
            "hidden_test_policy": "hidden tests are never part of the agent's workspace or context",
        })
        state.result = report
        state.status = "completed"
        state.finished_at = time.time()
        state.error = run.metadata.get("error")
        session.save()
        if progress:
            progress.update(f"completed {state.assignment_id}")

    # ── evaluation ───────────────────────────────────────────────────

    def _evaluate(
        self,
        session: SessionState,
        state: AssignmentState,
        workspace: Path,
        hidden_dir: Path,
        limits: SandboxLimits,
    ) -> dict[str, dict[str, Any]]:
        """Run each hidden-test file in the sandbox and record pass ratios.

        Hidden tests live OUTSIDE the agent workspace at all times: they are
        mounted read-only at /tests-hidden only during evaluation, never while
        the agent works, and they are never part of any dossier.
        """
        results: dict[str, dict[str, Any]] = {}
        eval_limits = SandboxLimits(
            memory=session.memory_limit, cpus=session.cpu_limit, timeout=session.exec_timeout
        )
        for test_file in sorted(p.name for p in hidden_dir.glob("test_*.py")):
            code, output, timed_out = run_command(
                workspace,
                hidden_dir,
                f"python -m pytest /tests-hidden/{test_file} -q --tb=no -p no:cacheprovider",
                eval_limits,
            )
            passed = failed = errors = 0
            import re

            match = re.search(r"(\d+) passed", output)
            if match:
                passed = int(match.group(1))
            match = re.search(r"(\d+) failed", output)
            if match:
                failed = int(match.group(1))
            if "error" in output and match is None and passed == 0:
                errors = 1
            if timed_out:
                errors += 1
            results[test_file] = {
                "passed": passed,
                "failed": failed,
                "errors": errors,
                "exit_code": code,
                "timed_out": timed_out,
                "output_tail": output[-1500:],
            }
        return results
