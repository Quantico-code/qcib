"""Run configuration.

Non-secret settings live in ``~/.qcib/config.yaml``. Secrets never do: the
config records only the *name* of the environment variable that holds an API
key, and the value is read from the process environment at runtime. Keys are
therefore never written to disk by QCIB, never printed, and never included in
reports.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

import yaml
from pydantic import BaseModel, Field, field_validator

DEFAULT_CONFIG_PATH = Path.home() / ".qcib" / "config.yaml"

CONTEXT_CHOICES = ("default", "8k", "16k", "32k", "64k", "128k", "256k")

_CONTEXT_TOKENS = {"8k": 8_192, "16k": 16_384, "32k": 32_768, "64k": 65_536, "128k": 131_072, "256k": 262_144}


class RunConfig(BaseModel):
    """User configuration for a benchmark run. Contains no secrets."""

    harness: str = "mock"
    track: str = Field(default="a", description="'a' (standardised) or 'b' (native harness)")
    model: str = ""
    endpoint: Optional[str] = None
    api_key_env: str = Field(
        default="OPENAI_API_KEY",
        description="Name of the environment variable holding the API key. The value is never stored by QCIB.",
    )
    suite: str = "pilot"
    context: str = "default"
    repetitions: int = Field(default=1, ge=1, le=5)
    output_dir: Optional[str] = None
    report_formats: list[str] = Field(default_factory=lambda: ["terminal", "json", "html"])
    exec_timeout: int = Field(default=600, ge=30, description="Seconds allowed per sandbox command")
    assignment_timeout: int = Field(default=1800, ge=60, description="Seconds allowed per assignment")
    memory_limit: str = "1g"
    cpu_limit: str = "1.0"
    submit_endpoint: Optional[str] = Field(
        default=None, description="Optional leaderboard submission endpoint. Submission is opt-in."
    )
    cli_command: Optional[str] = Field(
        default=None,
        description="Track B: the coding-agent command to run in the workspace, containing {prompt}.",
    )

    @field_validator("context")
    @classmethod
    def _check_context(cls, value: str) -> str:
        if value not in CONTEXT_CHOICES:
            raise ValueError(f"context must be one of {CONTEXT_CHOICES}")
        return value

    @field_validator("track")
    @classmethod
    def _check_track(cls, value: str) -> str:
        if value not in ("a", "b"):
            raise ValueError("track must be 'a' or 'b'")
        return value

    def api_key(self) -> Optional[str]:
        """Read the API key from the environment. The value is never cached."""
        return os.environ.get(self.api_key_env) or None

    def context_tokens(self) -> Optional[int]:
        """Target context window in tokens, or None for the harness default."""
        return _CONTEXT_TOKENS.get(self.context)


def load_config(path: Path = DEFAULT_CONFIG_PATH) -> RunConfig:
    path = Path(path)
    if not path.exists():
        return RunConfig()
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return RunConfig.model_validate(data)


def save_config(config: RunConfig, path: Path = DEFAULT_CONFIG_PATH) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = config.model_dump(mode="json", exclude_none=True)
    path.write_text(yaml.safe_dump(payload, sort_keys=False), encoding="utf-8")
    return path
