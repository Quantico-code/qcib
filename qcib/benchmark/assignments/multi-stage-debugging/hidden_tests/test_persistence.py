from queueproc.models import Task
from queueproc.persist import load, save


def test_roundtrip_restores_everything(tmp_path):
    tasks = [
        Task(id="a", payload="p1", attempts=2, status="failed", max_retries=3),
        Task(id="b", payload="p2", attempts=0, status="pending"),
    ]
    path = tmp_path / "queue.json"
    save(tasks, path)
    loaded = load(path)
    assert loaded == tasks


def test_roundtrip_is_idempotent(tmp_path):
    tasks = [Task(id="a", payload="p", attempts=1, status="retrying")]
    path = tmp_path / "queue.json"
    save(tasks, path)
    once = load(path)
    save(once, path)
    assert load(path) == tasks
