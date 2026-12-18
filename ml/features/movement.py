"""Per-channel recording summaries on original, unscaled samples. No guessed axes."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from datasets.base import ResearchRecording
from datasets.uiprmd import KINECT_POSITION_LAYOUT

VERSION = "feat-v2"
STATISTICS = ("min", "max", "mean", "std", "excursion")


class FeatureError(ValueError):
    """Raised when a recording cannot provide the schema's required channels."""


@dataclass(frozen=True)
class FeatureSpec:
    name: str
    meaning: str
    units: str


@dataclass(frozen=True)
class FeatureSchema:
    dataset: str
    channels: tuple[str, ...]
    units: str
    version: str = VERSION

    @property
    def specs(self) -> tuple[FeatureSpec, ...]:
        return tuple(
            FeatureSpec(f"{c}.{stat}", f"{c} {stat}", self.units)
            for c in self.channels
            for stat in STATISTICS
        ) + (FeatureSpec("duration_s", "elapsed seconds", "s"),)

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(s.name for s in self.specs)

    def describe(self) -> dict:
        return {
            "version": self.version,
            "dataset": self.dataset,
            "channels": list(self.channels),
            "missing_data": "none allowed",
            "features": [s.__dict__ for s in self.specs],
        }


SYNTHETIC_SCHEMA = FeatureSchema(
    "SYNTHETIC_DEV", tuple(f"joint{i}:c{j}" for i in range(4) for j in range(3)), "source units"
)
SCHEMAS = {
    "SYNTHETIC_DEV": SYNTHETIC_SCHEMA,
    "UIPRMD": FeatureSchema("UIPRMD", KINECT_POSITION_LAYOUT.channels, "source units"),
}


def schema_for(dataset: str) -> FeatureSchema:
    if dataset not in SCHEMAS:
        raise FeatureError(f"no verified feature schema for {dataset!r} (channel layout not yet verified)")
    return SCHEMAS[dataset]


def extract(rec: ResearchRecording, schema: FeatureSchema) -> np.ndarray:
    if (
        rec.dataset != schema.dataset
        or rec.layout.channels != schema.channels
        or rec.data.ndim != 2
        or rec.data.shape[1] != len(schema.channels)
    ):
        raise FeatureError("dataset or channel order mismatch")
    x = rec.data
    duration = rec.duration_s
    if len(x) < 2 or duration is None or not np.isfinite(duration) or duration <= 0:
        raise FeatureError("insufficient timing")
    if not np.isfinite(x).all():
        raise FeatureError("non-finite samples")
    stats = np.column_stack([x.min(0), x.max(0), x.mean(0), x.std(0), np.ptp(x, axis=0)])
    return np.append(stats.ravel(), duration)


def feature_matrix(recordings: list[ResearchRecording], schema: FeatureSchema) -> np.ndarray:
    return (
        np.stack([extract(r, schema) for r in recordings]) if recordings else np.empty((0, len(schema.names)))
    )
