# Troubleshooting

**`qcib run` stops with "Docker is not available"**
Install Docker and retry. QCIB refuses to execute model-generated work
unisolated by design.

**`Unknown harness '<id>'`**
Run `qcib harness list`. Third-party adapters must be registered before use.

**`<executable> is not installed`** (CLI harnesses)
QCIB searches common install locations (`/opt/homebrew/bin`,
`/usr/local/bin`, `~/.npm-global/bin`, `~/.local/bin`, …). If your agent lives
elsewhere, set its full path in `~/.qcib/config.yaml`
(`harnesses` → `executablePath` is honoured by the runner's resolution logic)
or make it available on one of those paths.

**`openai-agent requires an endpoint`**
Set `--endpoint` (a base URL ending in `/v1` is typical).

**`API key rejected` / 401**
The key is read from the env var named by `api_key_env`. Check it is exported
in the same shell.

**A session stopped midway**
`qcib resume <session-id>`. Completed assignments are never redone; failed
ones are retried from the pristine repository.

**Reports show "unavailable" for tokens**
Your harness does not expose token metrics. QCIB marks unavailable metrics
rather than inventing them.

**Hidden tests fail that should pass**
Run the assignment's hidden test manually inside the sandbox to see output:
`docker run --rm -v $PWD:/workspace -w /workspace python:3.12-slim bash -c
"pip install pytest && python -m pytest /tests-hidden/<file> -q"` (note: this
manual command has network; the real sandbox does not).
