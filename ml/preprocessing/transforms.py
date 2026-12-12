"""Deterministic sequence transforms for the 1D CNN input (P2, ``prep-v2``).

Policy:

* **Input checks**: 2-D ``(time, channel)``, expected channel count, all
  finite, at least ``min_frames`` frames. Anything else raises
  ``PreprocessError``; records are not repaired here.
* **Missing data**: no interpolation of gaps or NaN values. Recordings with
  non-finite values were already excluded by ``inclusion-v2``; any that reach
  this stage are rejected.
* **Resampling**: linear interpolation over normalised time onto
  ``target_length`` (128) evenly spaced points. This changes the time base only;
  the original frame count and duration are returned alongside so they are not
  lost. No DTW or other alignment.
* **Geometry**: no re-centring, rotation or body-size scaling by default. The
  coordinate frame of the research datasets is not verified (UI-PRMD
  components are ``c0..c2``), and arbitrary normalisation could erase
  clinically meaningful amplitude differences. ``center_joint`` is available
  only for when a dataset's semantics justify it.
* **Learned state**: ``ChannelScaler`` (per-channel mean / SD) is fitted only on
  the sequences passed to ``fit``, which the runner limits to training (or
  inner-training) recordings. Fitted state is saved as JSON under the ignored
  artifact root.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

VERSION = "prep-v2"


class PreprocessError(ValueError):
    """Raised for an input that the documented policy does not support."""


@dataclass(frozen=True)
class PreprocessConfig:
    target_length: int = 128
    min_frames: int = 10
    expected_channels: int | None = None
    center_joint_index: int | None = None  # index into joints; None = no re-centring
    components_per_joint: int = 3
    version: str = VERSION

    def to_dict(self) -> dict:
        return asdict(self)


def check_sequence(data: np.ndarray, config: PreprocessConfig) -> np.ndarray:
    if not isinstance(data, np.ndarray) or data.ndim != 2:
        raise PreprocessError("expected a 2-D (time, channel) array")
    if config.expected_channels is not None and data.shape[1] != config.expected_channels:
        raise PreprocessError(f"expected {config.expected_channels} channels, got {data.shape[1]}")
    if data.shape[0] < max(config.min_frames, 2):
        raise PreprocessError(f"sequence too short: {data.shape[0]} frames")
    arr = np.asarray(data, dtype=np.float64)
    if not np.isfinite(arr).all():
        raise PreprocessError("non-finite values are not interpolated (policy prep-v2)")
    return arr


def resample_linear(
    data: np.ndarray, target_length: int, timestamps_s: np.ndarray | None = None
) -> np.ndarray:
    """Linear interpolation of every channel onto ``target_length`` evenly spaced points."""
    if target_length < 2:
        raise PreprocessError("target_length must be at least 2")
    n = data.shape[0]
    src = np.linspace(0.0, 1.0, n)
    if timestamps_s is not None:
        src = np.asarray(timestamps_s, dtype=np.float64)
        if (
            src.shape != (n,)
            or not np.isfinite(src).all()
            or np.any(np.diff(src) <= 0)
            or np.any(np.diff(src) > 0.25)
        ):
            raise PreprocessError("invalid timestamps or gap above 250 ms")
    dst = np.linspace(src[0], src[-1], target_length)
    return np.stack([np.interp(dst, src, data[:, c]) for c in range(data.shape[1])], axis=1)


def center_on_joint(data: np.ndarray, joint_index: int, components: int) -> np.ndarray:
    start = joint_index * components
    origin = data[:, start : start + components]
    reps = data.shape[1] // components
    return data - np.tile(origin, (1, reps))


@dataclass(frozen=True)
class Prepared:
    sequence: np.ndarray  # (target_length, channel)
    original_frames: int
    original_duration_s: float | None


def prepare(
    data: np.ndarray,
    config: PreprocessConfig,
    sample_rate_hz: float | None = None,
    timestamps_s: np.ndarray | None = None,
) -> Prepared:
    arr = check_sequence(data, config)
    if config.center_joint_index is not None:
        arr = center_on_joint(arr, config.center_joint_index, config.components_per_joint)
    sequence = resample_linear(arr, config.target_length, timestamps_s)
    if timestamps_s is not None:
        duration = float(timestamps_s[-1] - timestamps_s[0])
    elif sample_rate_hz is not None:
        if not np.isfinite(sample_rate_hz) or sample_rate_hz < 4:
            raise PreprocessError("invalid sample rate or gap above 250 ms")
        duration = (len(arr) - 1) / sample_rate_hz
    else:
        duration = None
    return Prepared(sequence, len(arr), duration)


@dataclass
class ChannelScaler:
    """Per-channel standardisation fitted on training sequences only."""

    mean: np.ndarray | None = None
    scale: np.ndarray | None = None
    n_fit_sequences: int = 0

    def fit(self, sequences: Sequence[np.ndarray]) -> ChannelScaler:
        if not sequences:
            raise PreprocessError("cannot fit a scaler on zero training sequences")
        stacked = np.concatenate([np.asarray(s, dtype=np.float64) for s in sequences], axis=0)
        if not np.isfinite(stacked).all():
            raise PreprocessError("non-finite values in training sequences")
        self.mean = stacked.mean(axis=0)
        sd = stacked.std(axis=0)
        self.scale = np.where(sd > 1e-12, sd, 1.0)  # constant channels pass through unscaled
        self.n_fit_sequences = len(sequences)
        return self

    def transform(self, sequence: np.ndarray) -> np.ndarray:
        if self.mean is None or self.scale is None:
            raise PreprocessError("scaler is not fitted")
        if sequence.shape[-1] != self.mean.shape[0]:
            raise PreprocessError("channel count differs from the fitted scaler")
        return (sequence - self.mean) / self.scale

    def to_dict(self) -> dict:
        if self.mean is None or self.scale is None:
            raise PreprocessError("scaler is not fitted")
        return {
            "mean": self.mean.tolist(),
            "scale": self.scale.tolist(),
            "n_fit_sequences": self.n_fit_sequences,
        }

    @classmethod
    def from_dict(cls, raw: dict) -> ChannelScaler:
        return cls(np.asarray(raw["mean"]), np.asarray(raw["scale"]), int(raw["n_fit_sequences"]))


def save_state(path: Path, config: PreprocessConfig, scaler: ChannelScaler | None) -> None:
    """Write versioned config + fitted state locally (artifact root is git-ignored)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"config": config.to_dict(), "scaler": scaler.to_dict() if scaler else None}
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def load_state(path: Path) -> tuple[PreprocessConfig, ChannelScaler | None]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    scaler = ChannelScaler.from_dict(raw["scaler"]) if raw["scaler"] else None
    return PreprocessConfig(**raw["config"]), scaler
