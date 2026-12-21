# Context scaling

Context is a core QCIB research focus. Retention and utilisation are
measured separately:

- **Retention**: requirements introduced early in the material and re-checked
  by hidden tests later.
- **Utilisation**: planted facts (defaults, key names, contracts) that the
  implementation must apply — retrievable only from the provided context.
- **Accuracy**: exact facts must be retrieved correctly; invented repository
  details fail tests.
- **Degradation**: performance compared across context sizes.

## Running a context-scaled session

```bash
qcib run --context 32k
```

Target sizes: 8k, 16k, 32k, 64k, 128k, 256k. QCIB:

1. builds a dossier of the repository's own documentation scaled to the
   target (documented approximation: ~4 characters per token);
2. records the **configured** target and the **estimated** delivered size;
3. reports performance by context configuration.

Notes:

- Only run sizes the selected model and harness actually support. QCIB
  records what it delivered; it never treats the advertised window as proof
  of usable context.
- The long-context pilot assignment (`long-context`) plants its contract
  details mid-document, so retention and utilisation are directly tested.
