# First benchmark run

The fastest full pipeline check is the mock harness — it applies bundled
reference solutions so you can watch the entire flow without any model:

```bash
qcib run --harness mock
```

You will see the live progress panel, hidden tests running in the sandbox,
and a final report. Then:

```bash
qcib results
qcib report <session-id>        # writes JSON + HTML
```

**Important:** the mock harness is a plumbing check, not a model evaluation.
Its reports are labelled as self-test sessions and cannot be submitted to the
leaderboard.

## First real run

1. Configure a harness — see [harnesses](harnesses.md),
   [cloud models](cloud-models.md) or [local models](local-models.md).
2. Run:

```bash
qcib run
```

3. Interrupted? `qcib resume <session-id>` continues where you stopped;
   completed assignments are never redone.
4. Reports are written to `~/.qcib/sessions/<session-id>/reports/`.
