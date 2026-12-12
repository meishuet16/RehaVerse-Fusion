"""Run-manifest validation for offline experiments (shared contract §7, DRAFT).

Every offline run writes ``ml/artifacts/<run_id>/manifest.json``. Validation
guards against the most damaging reporting errors:

* metrics may only be attached to runs whose status is ``COMPLETED``;
* metrics must be finite numbers;
* synthetic inputs must be labelled as synthetic;
* the task must be one of the agreed, separate tasks (never merged).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

TASKS = frozenset(
    {
        "KIMORE_CTS_REGRESSION",
        "UIPRMD_M07_BINARY",
        "UIPRMD_M07_RULE_COMPARISON",
        "PILOT_VARIATION",
        "WATCH_FUSION",
        "SYNTHETIC_DEV",  # development-only smoke runs; must be is_synthetic
    }
)
STATUSES = frozenset({"PLANNED", "RUNNING", "COMPLETED", "FAILED", "NOT_RUN"})

REQUIRED_FIELDS = (
    "run_id",
    "task_id",
    "dataset",
    "dataset_version",
    "permission_id",
    "split_id",
    "model",
    "commit",
    "seed",
    "status",
    "is_synthetic",
)


class ManifestError(ValueError):
    """Raised when a run manifest violates the reporting rules."""


@dataclass(frozen=True)
class RunManifest:
    run_id: str
    task_id: str
    dataset: str
    dataset_version: str
    permission_id: str
    split_id: str
    model: str
    commit: str
    seed: int
    status: str
    is_synthetic: bool
    metrics: dict[str, float] = field(default_factory=dict)
    limitations: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> RunManifest:
        missing = [name for name in REQUIRED_FIELDS if name not in raw]
        if missing:
            raise ManifestError(f"missing fields: {', '.join(missing)}")
        manifest = cls(**{k: raw[k] for k in cls.__dataclass_fields__ if k in raw})
        manifest.validate()
        return manifest

    def validate(self) -> None:
        if self.task_id not in TASKS:
            raise ManifestError(f"unknown task_id {self.task_id!r}")
        if self.status not in STATUSES:
            raise ManifestError(f"unknown status {self.status!r}")
        if self.task_id == "SYNTHETIC_DEV" and not self.is_synthetic:
            raise ManifestError("SYNTHETIC_DEV runs must be marked is_synthetic")
        if not isinstance(self.seed, int):
            raise ManifestError("seed must be an integer")
        if self.metrics and self.status != "COMPLETED":
            raise ManifestError("metrics may only be reported for COMPLETED runs")
        for name, value in self.metrics.items():
            if not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ManifestError(f"metric {name!r} must be a finite number")
        if self.is_synthetic and "synthetic" not in " ".join(self.limitations).lower():
            raise ManifestError("synthetic runs must state that they are synthetic in limitations")
