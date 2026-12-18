"""KIMORE adapter (primary task ``KIMORE_CTS_REGRESSION``): ACCESS PENDING.

The December 2026 Drive audit found exercise-level scores without a trial key,
repeated files and unresolved clock and tracking semantics. Source details are
in docs/experiments/p2/DATA_SHEET.md. Keep real ingestion gated.

What is implemented and tested now, independent of the file layout, is the
explicit recording-to-target join in ``datasets.targets``: one Exercise 1
recording per subject joined to exactly one cTS row by subject identity, with
ambiguous, duplicate, conflicting, missing and non-finite targets rejected.
Directory order and disease group are never used as the target.
"""

from __future__ import annotations

from pathlib import Path

from datasets.base import AccessStatus, DatasetUnavailableError, LoadResult

NAME = "KIMORE"
TASK_ID = "KIMORE_CTS_REGRESSION"
EXERCISE_ID = "Es1"  # Exercise 1 (two-handed bar lift); observed Drive folder
PENDING_DETAIL = (
    "recording-level cTS linkage, timebase and tracking semantics unresolved "
    "(see docs/experiments/p2/DATA_ACCESS_AND_PROVENANCE.md)"
)


class KIMOREAdapter:
    name = NAME
    task_id = TASK_ID

    @staticmethod
    def raw_root(root: Path) -> Path:
        return root / "raw" / "kimore"

    def access_status(self, root: Path) -> AccessStatus:
        return AccessStatus.ACCESS_PENDING

    def load(self, root: Path) -> LoadResult:
        raise DatasetUnavailableError(NAME, AccessStatus.ACCESS_PENDING, PENDING_DETAIL)

    def audit(self, root: Path) -> dict:
        from datasets.kimore_source import inspect_es1

        return inspect_es1(self.raw_root(root))
