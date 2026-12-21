"""The scoring engine.

Rules of the engine:

* The model never grades itself. Scores come from hidden automated tests,
  build outcomes and observable behaviour recorded by the runner.
* Private chain-of-thought is never graded — only observable behaviour:
  files, commands, plans where surfaced, and final outcomes.
* Each piece of evidence belongs to exactly one criterion and one category
  (the rubric enforces this), so a single failure cannot silently subtract
  from five categories at once.
* Raw evidence is kept separately from weighted scores, so reports can be
  recalculated when scoring rules change.
"""

from __future__ import annotations

from typing import Any

from ..benchmark.models import Rubric
from .weights import CATEGORY_WEIGHTS, SCORING_VERSION


def criterion_score(test_result: dict[str, Any]) -> float:
    """Partial credit from one hidden-test file: passed / (passed+failed+errors)."""
    passed = int(test_result.get("passed", 0))
    failed = int(test_result.get("failed", 0)) + int(test_result.get("errors", 0))
    total = passed + failed
    if total == 0:
        return 0.0
    return round(100.0 * passed / total, 1)


def score_assignment(
    rubric: Rubric,
    test_results: dict[str, dict[str, Any]],
    context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Turn per-file hidden-test results into category scores and an overall score.

    ``test_results`` maps a hidden-test file name to
    ``{"passed": int, "failed": int, "errors": int, "output": str}``.
    """
    evidence: list[dict[str, Any]] = []
    categories: dict[str, dict[str, Any]] = {}

    for criterion in rubric.criteria:
        result = test_results.get(criterion.hidden_test)
        if result is None:
            score, detail = 0.0, "hidden test did not run"
            raw: dict[str, Any] = {"passed": 0, "failed": 0, "errors": 0}
        else:
            score = criterion_score(result)
            detail = "passed" if score == 100.0 else ("failed" if score == 0.0 else "partial")
            raw = {k: result.get(k, 0) for k in ("passed", "failed", "errors")}
        evidence.append({
            "criterion": criterion.name,
            "category": criterion.category,
            "weight": criterion.weight,
            "hidden_test": criterion.hidden_test,
            "score": score,
            "detail": detail,
            "raw": raw,
            "output_tail": (result.get("output_tail") or "")[-800:] if result else "",
        })
        bucket = categories.setdefault(
            criterion.category,
            {"category": criterion.category, "weight": CATEGORY_WEIGHTS.get(criterion.category, 0), "score": 0.0, "criteria": []},
        )
        bucket["criteria"].append({"name": criterion.name, "weight": criterion.weight, "score": score})

    category_scores: list[dict[str, Any]] = []
    for name in sorted(categories):
        bucket = categories[name]
        total_weight = sum(c["weight"] for c in bucket["criteria"]) or 1.0
        weighted = sum(c["weight"] * c["score"] for c in bucket["criteria"]) / total_weight
        bucket["score"] = round(weighted, 1)
        category_scores.append(bucket)

    overall = round(
        sum(entry["weight"] * entry["score"] for entry in category_scores)
        / sum(entry["weight"] for entry in category_scores or [{"weight": 1}]),
        1,
    )

    report = {
        "overall": overall,
        "categories": category_scores,
        "evidence": evidence,
        "scoring_version": SCORING_VERSION,
        "weights": CATEGORY_WEIGHTS,
    }
    if context:
        report["context"] = context
    return report
