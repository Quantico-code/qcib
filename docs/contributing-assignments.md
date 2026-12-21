# Contributing new assignments

The runner is task-agnostic: new assignments are data, not code changes.

1. Copy the structure from `qcib/benchmark/assignments/unfamiliar-feature/`:
   `task.yaml`, `rubric.yaml`, `repository/`, `hidden_tests/`, optionally
   `reference/`.
2. Follow the format in [assignment-format.md](assignment-format.md).
3. Validate: `qcib validate path/to/assignment`.
4. Test it yourself with the mock harness (add a reference solution) to
   confirm the hidden tests pass a correct implementation and fail an
   incomplete one.
5. Open a pull request. Assignments that train on benchmark test answers, or
   that cannot be verified automatically, will be rejected.

## Contamination policy

Held-out evaluation material is version-controlled with the suite. New tasks
enter through review, are versioned (`version:` in task.yaml), and once a
suite is formally published, its hidden tests are frozen for that version.
Publicly revealed hidden tests retire the affected tasks rather than being
"reused with modifications".
