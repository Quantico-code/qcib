# Security and sandboxing

Everything a model produces is untrusted. QCIB's design:

## What runs where

- **The harness/adapter** runs on your host (Track A's agentic loop calls your
  chosen endpoint; Track B runs your agent command on the host). QCIB cannot
  sandbox another product's software and does not pretend to.
- **All command execution requested through the tool executor**, and all
  **hidden-test runs**, execute inside a Docker sandbox:

  - `--network none` (no network access)
  - `--memory` and `--cpus` limits (default 1 GB / 1 CPU, configurable)
  - workspace mounted at `/workspace`
  - hidden tests mounted **read-only** at `/tests-hidden`, and only during
    evaluation — never while the agent works
  - host-enforced wall-clock timeout per command

## Failure behaviour

If Docker is unavailable, affected tasks **stop** with an explanation. QCIB
never falls back to unrestricted host execution.

## Limits of this isolation

Ordinary containerisation is not an absolute security boundary: containers
share the host kernel, and a root-in-container can, with kernel
vulnerabilities, escape. Stronger options for hostile workloads include a
user-namespaced Docker daemon, rootless podman, or VM-isolated runtimes
(gVisor-class). QCIB documents this rather than overclaiming.

Track B's host-side agent execution is an additional, explicitly-declared
limitation: the agent is your software running with your permissions.

## Secrets

API keys are read from environment variables at run time, never stored,
never printed, never placed in reports, and never sent anywhere except the
endpoint you configured.
