# Cloud model integration

Any OpenAI-compatible chat-completions endpoint can be evaluated:

```bash
qcib configure --harness openai-agent \
               --model <model-id> \
               --endpoint https://<provider>/v1 \
               --api-key-env <YOUR_KEY_ENV_VAR>
qcib run
```

## What is verified and what is not

- The **adapter loop mechanics** (tool calls, file writes, finish handling)
  are covered by integration tests against a local fixture server.
- **No live provider has been tested.** Until one is, the adapter is labelled
  implemented-but-not-live-verified in its metadata, and reports carry that
  note.
- Endpoints must support OpenAI-style tool calling for `openai-agent`. If
  yours does not, use the `http-chat` adapter — a single-shot, no-tools
  fallback whose limitations are stated in every report.

## Honesty rules

- The model never grades itself. Scoring comes from hidden tests and
  observable behaviour.
- A harness that cannot complete an assignment reports the limitation; QCIB
  does not silently degrade a task.
