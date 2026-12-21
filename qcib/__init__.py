"""QCIB — Quanti Code Intelligence Benchmark."""

__version__ = "0.1.0"

#: Version of the scoring rules. Reports record this so results can be
#: recalculated when the rules change without losing the raw evidence.
SCORING_VERSION = "scoring-1.0"

#: Version of the bundled task suite.
TASK_SUITE_VERSION = "pilot-1"

#: Version of the harness adapter contract implemented by qcib.adapters.base.
ADAPTER_CONTRACT_VERSION = "adapter-1"
