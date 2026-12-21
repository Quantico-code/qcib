"""Context intelligence: retention and utilisation are measured, not assumed.

QCIB distinguishes:

* **Context retention** — can the agent preserve requirements and facts that
  were introduced earlier (and later re-checked by hidden tests)?
* **Context utilisation** — does it actually use relevant information when
  making implementation decisions?
* **Context accuracy** — does it retrieve exact facts (signatures, keys,
  defaults) and prefer newer instructions over outdated ones, without
  inventing repository details?
* **Long-context degradation** — how does performance change as relevant
  context grows?

The dossier builder scales the amount of relevant context a run receives
(8k → 256k target sizes). Only sizes the harness can accept should be run;
QCIB records the *configured* target and the *estimated* delivered size —
the advertised context window is never confused with what a model can
effectively use.
"""

from __future__ import annotations

from pathlib import Path

# Rough, documented approximation: ~4 characters per token for code and
# English technical text. QCIB reports this as an estimate, never as an
# exact token count.
CHARS_PER_TOKEN = 4

_TEXT_SUFFIXES = {".md", ".txt", ".rst", ".yaml", ".yml", ".json", ".toml", ".cfg", ".ini", ".py"}
_SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv"}


def collect_text_files(repo_dir: Path) -> list[tuple[str, str]]:
    """(relative path, content) for the repository's text material, docs first."""
    docs: list[tuple[str, str]] = []
    code: list[tuple[str, str]] = []
    for path in sorted(repo_dir.rglob("*")):
        if not path.is_file() or path.suffix not in _TEXT_SUFFIXES:
            continue
        if any(part in _SKIP_DIRS for part in path.parts):
            continue
        relative = path.relative_to(repo_dir).as_posix()
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        (docs if path.suffix in {".md", ".txt", ".rst"} else code).append((relative, content))
    return docs + code


def build_dossier(repo_dir: Path, target_tokens: int | None) -> tuple[str, int]:
    """Build the context dossier and return (dossier_text, estimated_tokens).

    With no target, returns an empty dossier — the assignment stands alone.
    Material is included in the order it appears in the repository so that
    planted requirements keep their original position in the stream.
    """
    if not target_tokens:
        return "", 0
    target_chars = target_tokens * CHARS_PER_TOKEN

    files = collect_text_files(repo_dir)
    sections: list[str] = []
    used = 0
    index = 0
    # Cycle the material until the target size is reached, so long-context
    # runs genuinely receive a large, relevant (if repetitive) context.
    while used < target_chars and files and index < 64:
        relative, content = files[index % len(files)]
        section = f"--- {relative} ---\n{content}\n"
        sections.append(section)
        used += len(section)
        index += 1

    dossier = "".join(sections)
    if len(dossier) > target_chars:
        dossier = dossier[:target_chars]
    header = (
        "CONTEXT DOSSIER — repository and documentation material. Requirements "
        "may appear anywhere in this material; treat it as part of the assignment.\n\n"
    )
    return header + dossier, len(dossier) // CHARS_PER_TOKEN
