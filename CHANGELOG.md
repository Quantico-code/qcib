# Changelog

All notable changes to QCIB are documented here.

## [0.1.0] — pilot preview

### Added

- Command-line runner: `qcib run`, `resume`, `results`, `report`, `validate`,
  `configure`, `harness list/test`, `benchmark list`, `weights`, `version`,
  `submit`.
- Harness adapter contract (adapter-1) with four adapters: `mock` (self-test),
  `openai-agent` (standardised agentic loop), `http-chat` (single-shot fallback),
  `cli-agent` (Track B native harnesses).
- Pilot task suite `pilot-1`: three executable assignments with hidden tests
  and rubrics — `unfamiliar-feature`, `multi-stage-debugging`, `long-context`.
- Scoring engine (`scoring-1.0`): ten weighted categories, per-criterion
  partial credit, raw evidence preserved separately from weighted scores.
- Docker sandboxed execution: no network, CPU/memory limits, timeouts,
  read-only hidden tests, hard refusal when Docker is unavailable.
- Terminal live progress driven by real completion state; session persistence
  and resume; JSON/HTML report generation; session comparison.
- Opt-in result submission client (backend not yet deployed).
- Documentation set: installation, first run, harnesses, cloud/local models,
  adapter development, assignment format, scoring, context scaling, security,
  submission, troubleshooting, contributing assignments.

### Known limitations

- Pilot suite only: three assignments, covering six of ten categories.
- No live model provider has been tested; the agentic loop is covered by
  local fixture tests only.
- No leaderboard backend; submission has nowhere to send data yet.
- Token/cost metrics depend on harness support and are often unavailable.
- Track B runs the user's agent on the host, outside the sandbox — documented
  and labelled, not hidden.
