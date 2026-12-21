"""Sandboxed command execution for untrusted, model-generated work.

QCIB runs hidden tests and assignment commands inside Docker with:
  - no network (--network none)
  - CPU and memory limits (--cpus, --memory)
  - the assignment workspace mounted read-write (the code under test)
  - hidden evaluator tests mounted READ-ONLY at /tests-hidden
  - a wall-clock timeout enforced by the host

If Docker is unavailable, QCIB refuses to execute affected tasks and reports
why — it never silently falls back to unrestricted host execution.

Note on strength of isolation: ordinary containerisation is not an absolute
security boundary against a determined adversary, particularly with root
containers and kernel sharing. It is appropriate for measuring agent
behaviour, and appropriate mitigation is documented in docs/security.md
(user-namespaced daemons, VM-isolated runtimes, gVisor-class runtimes are
stronger options). QCIB states this rather than overclaiming.
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

SANDBOX_IMAGE = "python:3.12-slim"
PREPARED_IMAGE = "qcib-runner:3.12-pytest-pyyaml"


@dataclass
class SandboxLimits:
    memory: str = "1g"
    cpus: str = "1.0"
    timeout: int = 600


class SandboxUnavailable(RuntimeError):
    """Raised when the required isolation is missing. Never bypassed."""


def docker_available() -> bool:
    try:
        result = subprocess.run(
            ["docker", "version", "--format", "{{.Server.Version}}"],
            capture_output=True,
            text=True,
            timeout=20,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0


def ensure_image() -> bool:
    """Build the runner image (python + pytest) once, with network, before
    any untrusted code runs. The sandbox itself always runs with --network none."""
    if image_exists(PREPARED_IMAGE):
        return True
    dockerfile = (
        f"FROM {SANDBOX_IMAGE}\n"
        "RUN pip install --no-cache-dir pytest pyyaml\n"
    )
    result = subprocess.run(
        ["docker", "build", "-t", PREPARED_IMAGE, "-"],
        input=dockerfile.encode(),
        capture_output=True,
        timeout=600,
    )
    return result.returncode == 0


def image_exists(image: str) -> bool:
    result = subprocess.run(
        ["docker", "image", "inspect", image],
        capture_output=True,
        timeout=20,
    )
    return result.returncode == 0


def run_command(
    workspace: Path,
    hidden_tests_dir: Optional[Path],
    command: str,
    limits: SandboxLimits,
) -> tuple[int, str, bool]:
    """Run ``command`` with cwd=/workspace inside the sandbox.

    Returns (exit_code, combined_output, timed_out).
    """
    if not docker_available():
        raise SandboxUnavailable(
            "Docker is not available, so QCIB cannot isolate model-generated work. "
            "Install Docker Desktop or the Docker engine, then retry. QCIB does "
            "not fall back to unrestricted host execution."
        )
    if not ensure_image():
        raise SandboxUnavailable("Could not build the sandbox image (python + pytest).")

    argv = [
        "docker", "run", "--rm",
        "--network", "none",
        "--memory", limits.memory,
        "--cpus", limits.cpus,
        "-v", f"{workspace.resolve()}:/workspace",
        "-w", "/workspace",
    ]
    if hidden_tests_dir is not None and Path(hidden_tests_dir).exists():
        argv += ["-v", f"{Path(hidden_tests_dir).resolve()}:/tests-hidden:ro"]
    argv += [PREPARED_IMAGE, "bash", "-c", command]

    try:
        result = subprocess.run(argv, capture_output=True, text=True, timeout=limits.timeout)
        output = (result.stdout or "") + (result.stderr or "")
        return result.returncode, output, False
    except subprocess.TimeoutExpired as expired:
        output = ""
        if expired.stdout:
            output += expired.stdout.decode("utf-8", "replace") if isinstance(expired.stdout, bytes) else expired.stdout
        if expired.stderr:
            output += expired.stderr.decode("utf-8", "replace") if isinstance(expired.stderr, bytes) else expired.stderr
        return 124, output + "\n[sandbox] timed out", True
