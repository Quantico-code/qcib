# Assignment format

Each assignment is a directory:

```
<assignment_id>/
  task.yaml        the assignment specification
  rubric.yaml      the scoring rubric (criteria → categories)
  repository/      the pristine initial repository (copied per attempt)
  hidden_tests/    evaluator tests, never exposed to the agent
  reference/       optional: a reference solution (used by the mock harness)
```

## task.yaml

```yaml
assignment_id: my-assignment      # alphanumeric + dashes
version: "1"
difficulty: medium
title: Short title
description: |
  The full assignment text the agent receives. Requirements may be planted
  anywhere — long documents are a legitimate part of a long-context task.
deliverables:
  - what the agent must produce
permitted_tools: [read_file, write_file, run_command, finish]
requires_terminal: false          # if true, harnesses without terminal are refused
context_sensitive: false          # marks tasks suitable for context-scaling runs
max_execution_time: 1800
category_focus: [code_correctness]
```

## rubric.yaml

```yaml
assignment_id: my-assignment
criteria:
  - name: What is being judged
    category: code_correctness    # one of the ten QCIB categories
    weight: 0.5                   # weight within this rubric
    hidden_test: test_something.py  # a file in hidden_tests/
    description: How the judgement is made
```

Rules:

- Each criterion maps to exactly **one** hidden test file — one piece of
  evidence, one category. This is how the scoring engine avoids double
  counting.
- Category names must be among the ten QCIB categories (see `qcib weights`).
- Hidden tests run with the workspace as the working directory; add a
  `conftest.py` that inserts `os.getcwd()` into `sys.path` so the package
  under test imports.

## Validation

```bash
qcib validate path/to/my-assignment
```
