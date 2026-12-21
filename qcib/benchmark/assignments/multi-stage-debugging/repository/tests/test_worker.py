from queueproc.models import Task
from queueproc.worker import process


def test_process_increments_attempts():
    task = Task(id="t1", payload="x")
    seen = []

    def run(payload):
        seen.append(payload)
        return True

    assert process(task, run) is True
    assert task.attempts == 1
    assert seen == ["x"]


def test_process_records_failure():
    task = Task(id="t1", payload="x")
    assert process(task, lambda payload: False) is False
    assert task.attempts == 1
