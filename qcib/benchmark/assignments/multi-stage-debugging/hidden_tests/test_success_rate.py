from queueproc.models import Task
from queueproc.stats import success_rate


def test_rate_excludes_never_attempted_tasks():
    tasks = [
        Task(id="a", payload="p", status="completed", attempts=1),
        Task(id="b", payload="p", status="failed", attempts=2),
        Task(id="c", payload="p", status="pending", attempts=0),
        Task(id="d", payload="p", status="pending", attempts=0),
        Task(id="e", payload="p", status="completed", attempts=1),
    ]
    # 2 of the 3 attempted tasks completed.
    assert success_rate(tasks) == 66.7


def test_empty_queue_is_zero():
    assert success_rate([]) == 0.0


def test_no_attempted_tasks_is_zero():
    tasks = [Task(id="x", payload="p", status="pending", attempts=0)]
    assert success_rate(tasks) == 0.0
