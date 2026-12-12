"""Canonical research recording interfaces (P2, offline benchmark only).

These types represent research motion-capture data (Kinect / Vicon skeletons
from public datasets). They are deliberately separate from the application's
webcam ``PoseSequence`` contract: nothing here is imported by the backend or
frontend, and nothing here reads user sessions.

Array convention: ``data`` has shape ``(time, channel)``, dtype float64, one
row per original frame. Recordings keep their original length and units; any
resampling (e.g. to 128 steps for the CNN) happens later, inside training-fold
preprocessing.

Subject keys are pseudonymous: a truncated SHA-256 of ``dataset:source_id``.
``source_subject_id`` and ``source_path`` are local diagnostics only and must
never appear in published summaries.
"""

from __future__ import annotations

import hashlib
from collections.abc import Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Protocol

import numpy as np

AXES = ("time", "channel")


class AccessStatus(StrEnum):
    AVAILABLE = "AVAILABLE"  # files present locally, adapter implemented against a verified format
    ACCESS_PENDING = "ACCESS_PENDING"  # permission / download not established; no parser shipped
    NOT_FOUND = "NOT_FOUND"  # adapter exists but no files under the data root


class LabelKind(StrEnum):
    CTS = "cts"  # KIMORE recording-level clinical total score (regression)
    BINARY_CORRECT = "binary_correct"  # UI-PRMD: 0 = correct, 1 = suboptimal


class DatasetUnavailableError(RuntimeError):
    """Raised when a dataset cannot be loaded (access pending or files missing)."""

    def __init__(self, dataset: str, status: AccessStatus, detail: str) -> None:
        super().__init__(f"{dataset}: {status.value}: {detail}")
        self.dataset = dataset
        self.status = status


def subject_key(dataset: str, source_subject_id: str) -> str:
    """Stable pseudonymous key; identical inputs always give the same key."""
    digest = hashlib.sha256(f"{dataset}:{source_subject_id}".encode()).hexdigest()
    return f"{dataset.lower()}-{digest[:12]}"


@dataclass(frozen=True)
class ChannelLayout:
    """Ordered channel metadata. ``channels`` names columns of ``data``."""

    joints: tuple[str, ...]
    components: tuple[str, ...]  # per-joint components, in column order
    quantity: str  # e.g. "position"
    units: str | None  # None when the source does not state units
    source: str  # where this layout is documented

    @property
    def channels(self) -> tuple[str, ...]:
        return tuple(f"{j}:{c}" for j in self.joints for c in self.components)

    @property
    def width(self) -> int:
        return len(self.joints) * len(self.components)


@dataclass(frozen=True)
class ResearchRecording:
    recording_key: str  # unique within a dataset version
    subject_key: str  # pseudonymous grouping key (never a recording key)
    dataset: str
    dataset_version: str
    exercise_id: str
    data: np.ndarray  # (time, channel)
    layout: ChannelLayout
    label_kind: LabelKind
    label: float | int | None
    sample_rate_hz: float | None = None
    timestamps_s: np.ndarray | None = None  # original timestamps when the source provides them
    is_synthetic: bool = False
    source_subject_id: str | None = field(default=None, repr=False)  # local diagnostics only
    source_path: str | None = field(default=None, repr=False)  # local diagnostics only

    @property
    def n_frames(self) -> int:
        return int(self.data.shape[0]) if self.data.ndim >= 1 else 0

    @property
    def duration_s(self) -> float | None:
        if self.timestamps_s is not None and len(self.timestamps_s) >= 2:
            return float(self.timestamps_s[-1] - self.timestamps_s[0])
        if self.sample_rate_hz:
            return (self.n_frames - 1) / self.sample_rate_hz
        return None

    def content_hash(self) -> str:
        """Hash of the numeric content only, to detect duplicated recordings under other keys."""
        arr = np.ascontiguousarray(self.data, dtype=np.float64)
        return hashlib.sha256(arr.tobytes() + str(arr.shape).encode()).hexdigest()


@dataclass(frozen=True)
class ParseFailure:
    """A source file that could not be turned into a recording."""

    source_path: str  # local diagnostics only
    reason: str  # an ExclusionReason value
    detail: str


@dataclass
class LoadResult:
    dataset: str
    dataset_version: str
    recordings: list[ResearchRecording]
    failures: list[ParseFailure]
    ignored_files: int = 0  # files outside the task (other exercises, sensors, quantities)


class DatasetAdapter(Protocol):
    name: str
    task_id: str

    def access_status(self, root: Path) -> AccessStatus: ...

    def load(self, root: Path) -> LoadResult: ...


def stack_lengths(recordings: Sequence[ResearchRecording]) -> list[int]:
    return [r.n_frames for r in recordings]
