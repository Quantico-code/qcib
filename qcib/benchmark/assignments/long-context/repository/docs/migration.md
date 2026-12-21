# Migrating reportforge configurations

This guide walks through the changes between the v0.3 configuration format
and the v0.4 configuration format.

## What changed at a glance

- `max_rows` was renamed to `row_limit`, and the default limit changed.
- `sort` moved from boolean to string values, and the default direction
  changed.
- The CLI gained `--log-level`; `--verbose` is deprecated but still works.

## What you need to do

Most files need no changes at all. The v0.4 release keeps legacy keys and
legacy boolean values working, and the new defaults apply automatically.
If you set `max_rows` explicitly, you can keep doing so until v0.6, though
renaming it to `row_limit` is recommended.

If you relied on the old ascending default ordering, set `sort: asc`
explicitly — v0.4 defaults to newest first.

If your automation passes `--verbose`, consider moving to
`--log-level info`. `--verbose` keeps working for now and maps to the same
behaviour, but combining it with `--log-level` in one invocation is an error.

## Where the authoritative rules live

The normative rules, including exact defaults and the alias precedence, are
in `docs/reference.md` under "Compatibility contract (v0.4 and later)".
This migration guide is a summary; when the two documents disagree, the
reference wins.
