# Result submission

Submission is **optional and opt-in**. Local benchmarking works fully offline
with no account.

## Configuring

Add the submission endpoint to `~/.qcib/config.yaml`:

```yaml
submit_endpoint: https://<leaderboard-backend>/api/submissions
```

Then either `qcib run --submit` or `qcib submit <session-id>`.

## What is submitted

QCIB version, task-suite version, scoring version, model and harness
identifiers, evaluation track, overall and category scores, hidden-test pass
ratios, assignment completion, and reproducibility metadata.

## What is never submitted

API keys, private user files, unnecessary source code, personal information,
or hidden benchmark answers.

## Server-side expectations

Scores supplied by clients are not trusted evidence on their own. The
intended backend validates submissions against the declared suite and scoring
versions, checks hidden-test pass ratios for plausibility, and may require
accompanying logs or artifacts for verification. Invalid submissions can be
rejected. The backend is not part of the pilot release; until it exists,
`--submit` has nowhere to send data and results remain local.
