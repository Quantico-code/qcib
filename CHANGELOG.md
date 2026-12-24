
# Changelog

All notable changes to QCIB are documented here.

## [0.1.1] — pilot preview

### Added

- Hidden tests and rubric criteria covering the four categories the pilot
  previously left untested — software architecture, agentic autonomy, syntax
  and language accuracy, and reasoning and planning. The pilot now covers all
  ten scoring categories: 15 hidden test files, 39 tests.

### Fixed

- `qcib run` and `qcib resume` no longer crash at the end of a session with a
  `NameError`. The CLI now imports the terminal report function and passes the
  console to it.
- `qcib results <session-id>` no longer crashes with a `NameError`, and
  `qcib report <session-id>` no longer crashes with a `TypeError` after writing
  its JSON and HTML files.
- The session banner is printed once, not twice.
- HTML reports now show the number of completed assignments instead of the
  status word (`complete`/`partial`).
- `find_session()` resolves sessions against the current sessions root.

### Changed

- The 30-minute assignment limit is now enforced for the standardised Track A
  adapters: `openai-agent` stops when the limit is reached (each request also
  uses the remaining time), and `http-chat` caps its single request at the
  limit. Track B `cli-agent` already enforced it.
- Reports now record the harness version and a configuration snapshot
  (context, repetitions, timeouts, memory and CPU limits), and the HTML report
  shows the harness version and repetition count.
- Added CLI smoke tests that run without Docker so the run/results/report
  commands are covered in every environment.
- Package version bumped to 0.1.1.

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
