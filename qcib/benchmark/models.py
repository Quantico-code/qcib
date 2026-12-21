"""Assignment and rubric models, and the loader for the bundled task suite."""

from __future__ import annotations

from importlib import resources
from pathlib import Path
from typing import Optional

import yaml
from pydantic import BaseModel, Field, field_validator

from .. import TASK_SUITE_VERSION


class AssignmentSpec(BaseModel):
    assignment_id: str
    version: str = "1"
    difficulty: str = "medium"
    title: str
    description: str
    deliverables: list[str] = Field(default_factory=list)
    permitted_tools: list[str] = Field(default_factory=lambda: ["read_file", "write_file", "run_command", "finish"])
    requires_terminal: bool = False
    context_sensitive: bool = False
    max_execution_time: int = 1800
    category_focus: list[str] = Field(default_factory=list)

    @field_validator("assignment_id")
    @classmethod
    def _safe_id(cls, value: str) -> str:
        if not value.replace("-", "").isalnum():
            raise ValueError("assignment_id must be alphanumeric with dashes")
        return value

    @property
    def deliverables_text(self) -> str:
        return "\n".join(f"- {item}" for item in self.deliverables)

    @property
    def needs_terminal(self) -> bool:
        return self.requires_terminal


class RubricCriterion(BaseModel):
    name: str
    category: str
    weight: float = Field(ge=0, le=1)
    hidden_test: str  # test file name inside hidden_tests/, scored by pass ratio
    description: str = ""


class Rubric(BaseModel):
    assignment_id: str
    criteria: list[RubricCriterion]

    def categories(self) -> list[str]:
        seen = []
        for criterion in self.criteria:
            if criterion.category not in seen:
                seen.append(criterion.category)
        return seen


class Suite:
    """The bundled assignment suite (currently: pilot-1)."""

    def __init__(self) -> None:
        self.root = _assignments_root()
        self.assignments: list[AssignmentSpec] = []
        for directory in sorted(p for p in self.root.iterdir() if p.is_dir()):
            task_path = directory / "task.yaml"
            if task_path.exists():
                data = yaml.safe_load(task_path.read_text(encoding="utf-8"))
                self.assignments.append(AssignmentSpec.model_validate(data))

    def ids(self) -> list[str]:
        return [a.assignment_id for a in self.assignments]

    def get(self, assignment_id: str) -> tuple[AssignmentSpec, Rubric, Path, Path]:
        """Returns (spec, rubric, repository_dir, hidden_tests_dir)."""
        for spec in self.assignments:
            if spec.assignment_id == assignment_id:
                directory = self.root / assignment_id
                rubric = Rubric.model_validate(
                    yaml.safe_load((directory / "rubric.yaml").read_text(encoding="utf-8"))
                )
                return spec, rubric, directory / "repository", directory / "hidden_tests"
        raise KeyError(f"Assignment '{assignment_id}' is not part of suite {TASK_SUITE_VERSION}")


def _assignments_root() -> Path:
    """Works both from an editable install and a wheel."""
    candidate = Path(__file__).resolve().parent / "assignments"
    if candidate.exists():
        return candidate
    # Fallback: packaged data (hatchling includes it via force-include in pyproject).
    import qcib

    root = Path(qcib.__file__).resolve().parent
    return root / "benchmark" / "assignments"
