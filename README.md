
# QCIB — Quanti Code Intelligence Benchmark

An independent, reproducible command-line benchmark for AI coding models, built by
[Quanti AI](https://quanti-ai.co.uk/benchmark/).

QCIB evaluates how effectively AI models and coding agents perform **real software
engineering work**: understanding unfamiliar repositories, planning changes,
implementing features, debugging interacting defects and holding long-context
requirements — with sandboxed execution, hidden evaluation tests and weighted
multi-category scoring.

> **Status: v0.1.1 pilot preview.** Three executable pilot assignments are
> included, and the pilot rubric covers all ten scoring categories (15 hidden test files, 39 tests). This is not yet a statistically mature benchmark; no leaderboard
> results are published, and pilot scores must not be treated as definitive
> rankings.

## Install

```bash
pip install git+https://github.com/Quantico-code/qcib.git
qcib --help
```

(PyPI publication is planned; until then install from this repository.)

## Quick start

```bash
qcib version
qcib benchmark list            # see the pilot suite
qcib harness list              # see the adapters
qcib configure                 # write ~/.qcib/config.yaml (no secrets stored)
qcib run                       # run the pilot suite with the configured harness
qcib results                   # list sessions and scores
qcib report <session-id>        # write JSON + self-contained HTML reports
```

## Harnesses

QCIB is harness-independent. Adapters implement a small, versioned contract
(`initialise_session`, `submit_assignment`, `collect_response`, …) and translate
QCIB assignments into the harness's own protocol.

| Adapter | Track | Notes |
| --- | --- | --- |
| `mock` | A | Self-test adapter that applies reference solutions. Not a model. |
| `openai-agent` | A | Standardised agentic loop over any OpenAI-compatible endpoint, with sandboxed tools. |
| `cli-agent` | B | Drive your own coding agent CLI (Track B: model-plus-harness system). |
| `http-chat` | A | Plain chat endpoint; limited capability — see docs. |

## Tracks

- **Track A — Standardised harness.** Every model runs under the same controlled
  harness, tool permissions and conditions. This is the comparison track.
- **Track B — Native harness.** Bring your own coding agent. This measures the
  model-plus-harness system. Results are never merged with Track A.

## Security

Model-generated code is untrusted. Hidden tests and repository commands run
inside a Docker sandbox with no network, CPU/memory limits and a wall-clock
timeout. If Docker is unavailable, QCIB refuses to execute affected tasks
rather than falling back to unrestricted host execution. Containerisation is
not an absolute security boundary — see `docs/security.md`.

## Documentation

See [`docs/`](docs/): installation, first run, harness configuration, adapter
development, assignment format, scoring methodology, context scaling, security,
result submission and troubleshooting.

## Licence

Apache-2.0. Hidden evaluation tests are version-controlled but are not part of
the public leaderboard dataset until a suite is formally released.
