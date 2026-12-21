# Installation

Requirements: Python 3.11+ and Docker (for sandboxed evaluation).

```bash
pip install git+https://github.com/Quantico-code/qcib.git
qcib version
```

`qcib version` reports whether Docker is available. Without Docker, `qcib run`
will refuse to execute assignments rather than run unisolated work — see
[security](security.md).

## Verify the install

```bash
qcib harness list
qcib benchmark list
qcib weights
```

## Supported platforms

Only Linux CI environments (GitHub Actions ubuntu runners) and Docker Desktop
setups have been exercised so far. macOS and Windows hosts with Docker
Should work, but they are **not tested** — please report what you find in an
issue rather than assuming.
