"""KIMORE adapter (primary task ``KIMORE_CTS_REGRESSION``): ACCESS PENDING.

The official distribution could not be reached on 12 Dec 2026 and the archive
layout, file formats, joint order, units and clinical-score files have not been
seen. A speculative file parser is therefore **not** shipped: ``load`` raises
``DatasetUnavailableError`` even if files are present, until the layout has been
verified against the official archive and recorded in
``docs/experiments/p2/DATA_ACCESS_AND_PROVENANCE.md``.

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
EXERCISE_ID = "Es1"  # Exercise 1 (two-handed bar lift); exact source token to be confirmed
PENDING_DETAIL = (
    "official archive not yet obtained or verified; no file parser is shipped "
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
