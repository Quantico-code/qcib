# Harness configuration

`qcib configure` writes non-secret settings to `~/.qcib/config.yaml`:

```bash
qcib configure --harness openai-agent \
               --model your-model-id \
               --endpoint https://api.example.com/v1 \
               --api-key-env OPENAI_API_KEY
```

## Secret handling

QCIB **never stores API keys**. The config records only the *name* of the
environment variable that holds the key. Before a run:

```bash
export OPENAI_API_KEY=...
```

Keys are read at run time, never printed, and never included in reports.

## Track A vs Track B

- **Track A (`--track a`)** — standardised harness. Every model is measured
  under the same conditions. Use `openai-agent`, `http-chat` or `mock`.
- **Track B (`--track b`)** — native harness. Bring your own coding agent:

```bash
qcib configure --harness cli-agent --track b \
               --cli-command "freebuff -p {prompt}"
```

Track B runs *your* agent on the host — its actions are outside QCIB's
sandbox (documented in [security](security.md)) — while hidden tests remain
sandboxed. Track B results measure the model-plus-harness system and are
never merged with Track A.

## Testing a harness

```bash
qcib harness test openai-agent
```

Reports capabilities and whether `initialise_session` succeeds with your
configuration.
