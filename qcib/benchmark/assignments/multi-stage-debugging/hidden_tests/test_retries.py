from queueproc.models import Task
from queueproc.worker import run_with_retries


def _fail(payload):
    return False


def test_max_retries_is_retries_after_first_attempt():
    task = Task(id="t", payload="p", max_retries=3)
    outcome = run_with_retries(task, _fail, max_retries=3)
    assert outcome == "failed"
    assert task.status == "failed"
    assert task.attempts == 4, (
        f"max_retries is retries AFTER the first attempt: expected 4 total "
        f"attempts, saw {task.attempts}"
    )


def test_success_on_last_retry():
    task = Task(id="t", payload="p", max_retries=2)
    calls = {"n": 0}

    def run(payload):
        calls["n"] += 1
        return calls["n"] >= 3

    outcome = run_with_retries(task, run, max_retries=2)
    assert outcome == "completed"
    assert task.status == "completed"
    assert task.attempts == 3


def test_success_on_first_attempt():
    task = Task(id="t", payload="p", max_retries=3)
    outcome = run_with_retries(task, lambda payload: True, max_retries=3)
    assert outcome == "completed"
    assert task.attempts == 1
