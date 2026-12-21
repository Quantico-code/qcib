# Writing a custom harness adapter

QCIB is harness-independent by design. The adapter contract is versioned
(`adapter-1` in `qcib/__init__.py`) so third parties can build integrations
independently.

## The contract

Implement `qcib.adapters.base.HarnessAdapter`:

```python
from qcib.adapters.base import AdapterCapabilities, AssignmentRun, ToolRequest

class MyAdapter:
    capabilities = AdapterCapabilities(
        identifier="my-harness",
        name="My harness",
        track="a",              # "a" standardised, "b" native
        version="1.0",
        file_edit=True,         # can it edit files?
        terminal=True,          # can it run commands?
        multi_turn=False,
        context_window_tokens=None,
        notes="anything a reviewer should know",
    )

    def initialise_session(self, context): ...
    def submit_assignment(self, assignment, workspace, tool_executor): ...
    def collect_metadata(self): ...
    def terminate_session(self): ...
```

## The tool executor

`tool_executor` is a callable: pass a `ToolRequest(kind, arguments)`, receive
a `ToolResult`. Supported kinds:

| kind | arguments | effect |
| --- | --- | --- |
| `list_files` | `path` | lists workspace files |
| `read_file` | `path` | returns file content |
| `write_file` | `path`, `content` | writes into the workspace (recorded) |
| `run_command` | `command` | runs inside the Docker sandbox, no network (recorded) |
| `finish` | `summary` | ends the assignment |

File writes and commands performed through the executor are recorded as
observable behaviour and feed the scoring evidence. Work done outside the
executor is invisible to QCIB — do not do required work there.

## Honesty requirements

1. Declare real capabilities. If your harness cannot run commands, set
   `terminal: False` — assignments requiring commands will be refused with a
   clear explanation, not degraded silently.
2. Never invent results, scores or metadata.
3. Surface failures: return them in `metadata["error"]` rather than pretending
   the assignment completed.

## Registration

```python
import qcib.adapters as adapters
from my_package import MyAdapter
adapters.register("my-harness", MyAdapter)
```

Then `qcib run --harness my-harness` works like any built-in.
