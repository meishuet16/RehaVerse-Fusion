"""Documented movement feature vectors for the feature baselines (``feat-v1``).

These are offline research features computed from Kinect/Vicon-style joint
positions in the dataset's own coordinate frame. They are not P3's production
webcam features and do not replace or duplicate them.

Per selected joint (3 position components, source units):

* ``excursion``: maximum Euclidean distance from the joint's first-frame position;
* ``path_length``: sum of frame-to-frame Euclidean displacements;
* ``temporal_sd``: RMS distance of the joint from its mean position over time
  (temporal variability).

Global:

* ``duration_s``: frame count / documented sample rate (only when the rate is
  documented).

Excluded on purpose: joint angles, trunk deviation and smoothness. They need
verified axis directions or timing semantics, which are not yet confirmed for
either dataset. Never used: subject or recording identifiers, file paths,
diagnosis or group, labels, or statistics of other recordings. Each feature
depends only on its own recording. Missing data: none allowed (non-finite
input raises).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from datasets.base import ResearchRecording

VERSION = "feat-v1"
PER_JOINT = (
    ("excursion", "max distance from first-frame position"),
    ("path_length", "sum of frame-to-frame displacements"),
    ("temporal_sd", "RMS distance from mean position over time"),
)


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
    joints: tuple[str, ...]
    position_units: str | None
    sample_rate_hz: float | None  # documented rate; None disables duration
    version: str = VERSION

    @property
    def specs(self) -> tuple[FeatureSpec, ...]:
        units = self.position_units or "source units"
        out = [FeatureSpec(f"{j}.{n}", f"{j}: {m}", units) for j in self.joints for n, m in PER_JOINT]
        if self.sample_rate_hz:
            out.append(FeatureSpec("duration_s", "recording duration", "s"))
        return tuple(out)

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(s.name for s in self.specs)

    def describe(self) -> dict:
        return {
            "version": self.version,
            "dataset": self.dataset,
            "required_joints": list(self.joints),
            "missing_data": "none allowed",
            "features": [s.__dict__ for s in self.specs],
        }


# UI-PRMD m07 (standing shoulder abduction, either arm): distal arm joints from Table 2.
UIPRMD_M07_SCHEMA = FeatureSchema(
    dataset="UIPRMD",
    joints=("left_forearm", "left_hand", "right_forearm", "right_hand"),
    position_units="mm",
    sample_rate_hz=30.0,
)
SYNTHETIC_SCHEMA = FeatureSchema(
    dataset="SYNTHETIC_DEV", joints=("joint0", "joint1"), position_units=None, sample_rate_hz=30.0
)
SCHEMAS = {"UIPRMD": UIPRMD_M07_SCHEMA, "SYNTHETIC_DEV": SYNTHETIC_SCHEMA}


def schema_for(dataset: str) -> FeatureSchema:
    if dataset not in SCHEMAS:
        raise FeatureError(f"no verified feature schema for {dataset!r} (channel layout not yet verified)")
    return SCHEMAS[dataset]


def _joint_positions(rec: ResearchRecording, joint: str) -> np.ndarray:
    layout = rec.layout
    if layout.quantity != "position" or len(layout.components) != 3:
        raise FeatureError("feature schema requires 3-component joint positions")
    if joint not in layout.joints:
        raise FeatureError(f"required joint {joint!r} missing from layout")
    start = layout.joints.index(joint) * 3
    return np.asarray(rec.data[:, start : start + 3], dtype=np.float64)


def extract(rec: ResearchRecording, schema: FeatureSchema) -> np.ndarray:
    if rec.data.ndim != 2 or rec.n_frames < 2:
        raise FeatureError("need a 2-D sequence with at least 2 frames")
    if not np.isfinite(rec.data).all():
        raise FeatureError("non-finite values (missing data not permitted)")
    values: list[float] = []
    for joint in schema.joints:
        pos = _joint_positions(rec, joint)
        steps = np.linalg.norm(np.diff(pos, axis=0), axis=1)
        values.append(float(np.max(np.linalg.norm(pos - pos[0], axis=1))))
        values.append(float(np.sum(steps)))
        values.append(float(np.sqrt(np.mean(np.sum((pos - pos.mean(axis=0)) ** 2, axis=1)))))
    if schema.sample_rate_hz:
        values.append(rec.n_frames / schema.sample_rate_hz)
    return np.asarray(values, dtype=np.float64)


def feature_matrix(recordings: list[ResearchRecording], schema: FeatureSchema) -> np.ndarray:
    return (
        np.stack([extract(r, schema) for r in recordings]) if recordings else np.empty((0, len(schema.names)))
    )
