"""Unit tests for the scoring engine."""

from qcib.benchmark.models import Rubric, RubricCriterion
from qcib.scoring.engine import criterion_score, score_assignment
from qcib.scoring.weights import CATEGORY_WEIGHTS


def test_criterion_score_partial_credit():
    assert criterion_score({"passed": 4, "failed": 1, "errors": 0}) == 80.0
    assert criterion_score({"passed": 0, "failed": 2, "errors": 0}) == 0.0
    assert criterion_score({"passed": 3, "failed": 0, "errors": 0}) == 100.0
    assert criterion_score({"passed": 0, "failed": 0, "errors": 0}) == 0.0


def test_weights_total_100():
    assert sum(CATEGORY_WEIGHTS.values()) == 100


def _rubric():
    return Rubric(
        assignment_id="test",
        criteria=[
            RubricCriterion(name="c1", category="code_correctness", weight=0.6, hidden_test="t1.py"),
            RubricCriterion(name="c2", category="debugging", weight=1.0, hidden_test="t2.py"),
        ],
    )


def test_score_assignment_categories_and_overall():
    results = {
        "t1.py": {"passed": 4, "failed": 1, "errors": 0},  # 80.0
        "t2.py": {"passed": 1, "failed": 0, "errors": 0},  # 100.0
    }
    report = score_assignment(_rubric(), results)
    categories = {c["category"]: c["score"] for c in report["categories"]}
    assert categories["code_correctness"] == 80.0
    assert categories["debugging"] == 100.0
    # Per-assignment overall is renormalised over the categories the rubric covers.
    assert report["overall"] == round((14 * 80 + 10 * 100) / 24, 1)
    assert report["scoring_version"]


def test_missing_hidden_test_scores_zero():
    report = score_assignment(_rubric(), {})
    assert report["overall"] == 0.0
    assert report["evidence"][0]["detail"] == "hidden test did not run"


def test_evidence_records_raw_counts():
    results = {"t1.py": {"passed": 2, "failed": 2, "errors": 0}}
    report = score_assignment(_rubric(), results)
    evidence = report["evidence"][0]
    assert evidence["raw"] == {"passed": 2, "failed": 2, "errors": 0}
    assert evidence["score"] == 50.0
