# Local model integration

Local models are evaluated through the same adapters — QCIB never talks to
a model directly, it talks to a harness:

- **Ollama, llama.cpp, MLX, LM Studio, vLLM**: expose an OpenAI-compatible
  endpoint, then configure `openai-agent` (or `http-chat`) with
  `--endpoint http://127.0.0.1:<port>/v1` and no API key:

  ```bash
  qcib configure --harness openai-agent \
                 --model <local-tag> \
                 --endpoint http://127.0.0.1:11434/v1 \
                 --api-key-env QCIB_UNUSED
  ```

  (`QCIB_UNUSED` is simply an env var name that is not set — local models need
  no key, and QCIB requires no account.)

- **CLI coding agents** (e.g. a local agent command): use Track B:

  ```bash
  qcib configure --harness cli-agent --track b \
                 --cli-command "your-agent -p {prompt}"
  ```

The benchmark runs offline apart from the harness's own requirements.
