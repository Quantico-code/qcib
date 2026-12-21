# Changelog

All notable changes to reportforge are documented here. Dates are ISO.
The format is inspired by Keep a Changelog; versions are semantic.

## [Unreleased]

- Nothing yet. The next release line is v0.4.

## [0.3.2] — 2026-05-02

### Fixed

- `build` no longer mutates the caller's row list.

## [0.3.1] — 2026-03-19

### Added

- `examples/basic.yaml` demonstrates the current configuration format.

## [0.3.0] — 2026-01-28

### Added

- `sort` configuration key: when set to `true`, rows are ordered newest first.

## [0.2.0] — 2025-11-04

### Added

- `max_rows` configuration key with a default of 100 delivered rows.
- `--verbose` CLI flag for verbose output.

## [0.1.0] — 2025-08-12

### Added

- Initial release: `load_config`, `build`, and the `reportforge.cli` module.
