"""Unit tests for the bundled pilot suite."""

from qcib import TASK_SUITE_VERSION
from qcib.benchmark.models import Suite


def test_pilot_suite_has_three_assignments():
    suite = Suite()
    assert suite.ids() == ["long-context", "multi-stage-debugging", "unfamiliar-feature"]


def test_every_rubric_matches_its_assignment():
    suite = Suite()
    for assignment_id in suite.ids():
        spec, rubric, repo_dir, hidden_dir = suite.get(assignment_id)
        assert rubric.assignment_id == assignment_id
        assert repo_dir.is_dir()
        assert hidden_dir.is_dir()
        assert (repo_dir / "pyproject.toml").exists()


def test_hidden_tests_exist_for_every_criterion():
    suite = Suite()
    for assignment_id in suite.ids():
        _, rubric, _, hidden_dir = suite.get(assignment_id)
        for criterion in rubric.criteria:
            assert (hidden_dir / criterion.hidden_test).exists(), (
                f"{assignment_id}: {criterion.name} references missing test"
            )


def test_categories_are_known():
    from qcib.scoring.weights import CATEGORY_WEIGHTS

    suite = Suite()
    for assignment_id in suite.ids():
        _, rubric, _, _ = suite.get(assignment_id)
        for criterion in rubric.criteria:
            assert criterion.category in CATEGORY_WEIGHTS, (
                f"{assignment_id}: unknown category {criterion.category}"
            )


def test_suite_version_is_pilot():
    assert TASK_SUITE_VERSION == "pilot-1"
