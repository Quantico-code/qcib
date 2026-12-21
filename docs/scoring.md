# Scoring methodology

## Principles

1. **The model never grades itself.** Scores come from hidden automated
   tests, build outcomes and observable behaviour recorded by the runner.
2. **No private chain-of-thought is graded.** Only observable behaviour:
   files written, commands run, responses and final outcomes.
3. **One piece of evidence, one category.** Each hidden test file belongs to
   exactly one rubric criterion and one category — a single failure cannot
   silently subtract from five categories.
4. **Raw evidence is preserved separately** from weighted scores, so reports
   can be recalculated when scoring rules change (recorded as
   `scoring_version`).

## Weights (QCIB 1.0 proposal)

See `qcib weights` for the current table. Pilot-1 assignments cover a subset
of the ten categories; the pilot overall score is renormalised over the
categories its rubrics actually cover. The full 1.0 suite is intended to
cover all ten.

## Calculation

1. Each criterion's hidden test file runs in the sandbox.
2. Criterion score = passed / (passed + failed + errors) × 100.
3. Category score = weighted mean of its criteria.
4. Assignment overall = Σ(category weight × category score) / Σ(weights
   covered by the assignment).
5. Session overall = the same, over category means across repetitions and
   assignments.

## What is deliberately NOT scored

- Private chain-of-thought.
- Style preferences without a rubric basis.
- Anything the harness does not expose.

## Limitations

- Partial credit comes from test granularity; fine-grained tests give finer
  partial credit.
- Human-assessed qualities (see the website methodology section) are planned,
  not implemented, in the pilot suite.
