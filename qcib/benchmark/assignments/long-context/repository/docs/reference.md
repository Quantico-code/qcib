# reportforge reference

This document is the full reference for reportforge's configuration surface.
It accumulates material release by release; sections are ordered roughly by
topic, not by version, so read all of it before changing configuration code.

## 1. Overview

reportforge turns a list of raw rows — dictionaries with at least `date` and
`event` keys — into a delivered report: ordered, limited, and counted. The
delivered report is a plain dictionary with `rows` and `count` keys.

## 2. Row shape

Every row must be a dictionary with:

- `date`: an ISO date string, used for ordering;
- `event`: a short string describing the row.

Rows may carry additional keys; reportforge passes them through untouched.

## 3. Delivery semantics

The delivered report contains at most `row_limit` rows. The `count` field is
the number of rows actually delivered, which may be smaller than the limit
when the input is shorter. Ordering is applied before the limit is applied —
so the limit always keeps the first rows of the ordered sequence, never a
random subset.

## 4. Sorting

Rows are ordered by the tuple `(date, event)`. The direction is controlled by
the `sort` configuration key. Historically the direction was controlled by a
boolean; see the compatibility contract in section 7 for the mapping rules.

## 5. Limits

The delivered row limit is controlled by the `row_limit` configuration key.
Historically this key was named `max_rows`; see the compatibility contract.

## 6. Errors and exit codes

The CLI exits 0 on success. Argument errors exit 2. Malformed configuration
files raise, and the resulting traceback is the user's problem — there is no
catch-all handler, and none is planned.

## 7. Compatibility contract (v0.4 and later)

This section is normative for v0.4. It supersedes any earlier description in
this document where the two conflict.

**C1 — `row_limit` (int).** The delivered-row limit key is `row_limit`. The
new default is **500**. Pre-0.4, the default was 100 under the old key name.

**C2 — `max_rows` deprecated alias.** The old key `max_rows` continues to work
as an alias until v0.6: when `row_limit` is absent, `max_rows` is used as the
row limit. When both are present, `row_limit` wins. When neither is present,
the new default of 500 applies.

**C3 — `sort` (string).** `sort` accepts `"desc"` (newest first) or `"asc"`
(oldest first). The **default is `"desc"`** — this is a behaviour change from
v0.3, whose default was ascending.

**C4 — legacy booleans for `sort`.** Legacy configuration files used booleans.
They keep working: `sort: true` maps to `"desc"`, and `sort: false` maps to
`"asc"`. This preserves what those files actually did in v0.3.

**C5 — CLI logging flags.** The CLI gains `--log-level` with values
`debug`, `info` and `warning`, defaulting to `info`. The old `--verbose`
flag is deprecated but still accepted: it maps to `--log-level info` and
prints a deprecation notice containing the word "deprecated" to stderr.
Passing both `--verbose` and `--log-level` in the same invocation is an
argument error (exit code 2), because the intent would be ambiguous.

**C6 — public API.** The function names `load_config` and `build` do not
change. `load_config` returns the new keys (`row_limit`, `sort`); `build`
consumes them.

## 8. Non-goals

reportforge does not read databases, does not schedule anything, and does not
format currencies. Keep it small.
