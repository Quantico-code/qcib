"""Adapter registry. Third-party adapters can be registered here."""

from __future__ import annotations

from typing import Callable, Dict, Type

from .base import HarnessAdapter

_REGISTRY: Dict[str, Callable[[], HarnessAdapter]] = {}


def register(identifier: str, factory: Callable[[], HarnessAdapter]) -> None:
    _REGISTRY[identifier] = factory


def get(identifier: str) -> HarnessAdapter:
    if identifier not in _REGISTRY:
        raise KeyError(
            f"Unknown harness '{identifier}'. Known: {', '.join(sorted(_REGISTRY))}. "
            "See `qcib harness list`."
        )
    return _REGISTRY[identifier]()


def available() -> dict[str, dict]:
    out: dict[str, dict] = {}
    for identifier, factory in sorted(_REGISTRY.items()):
        caps = factory().capabilities
        out[identifier] = {
            "name": caps.name,
            "track": caps.track,
            "version": caps.version,
            "file_edit": caps.file_edit,
            "terminal": caps.terminal,
            "notes": caps.notes,
        }
    return out


def _register_builtin() -> None:
    from .mock import MockHarness
    from .http_chat import HTTPChatAdapter
    from .openai_agent import OpenAIAgentAdapter
    from .cli_agent import CLIAgentAdapter

    register("mock", MockHarness)
    register("openai-agent", OpenAIAgentAdapter)
    register("http-chat", HTTPChatAdapter)
    register("cli-agent", CLIAgentAdapter)


_register_builtin()
