"""P4-internal synthetic angle inputs, NOT a shared wire or PoseSequence contract.

Geometry, quality gates and capture-slot mapping belong to P3/P1. No adapter from
their unapproved interfaces is supplied here. Samples retain original time and IDs.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, replace

INPUT_VERSION = "p4-internal-angle-input-v1"


class ReplayInputError(ValueError):
    """Stable internal reason code; not a shared HTTP error or wire schema."""

    def __init__(self, code: str, detail: str):
        self.code = code
        self.input_version = INPUT_VERSION
        super().__init__(f"{code}: {detail}")


@dataclass(frozen=True)
class AngleSample:
    frame_id: int
    t_ms: float
    angles_deg: tuple[float, ...] | None
    # Explicit input fact, not inferred from sparse IDs or median frame cadence.
    continuous_from_previous: bool = True


def finite_number(value: object) -> bool:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def validate_samples(
    samples: Sequence[AngleSample], *, allow_missing: bool = False, expected_channels: int | None = None
) -> int:
    """Reject malformed inputs before numerical work; return angle channel count."""
    if expected_channels is not None and (type(expected_channels) is not int or expected_channels < 1):
        raise ReplayInputError("INVALID_CHANNEL_CONFIG", "expected channel count must be a positive integer")
    if not samples:
        raise ReplayInputError("EMPTY_SEQUENCE", "empty angle sequence")
    width = None
    previous = None
    for sample in samples:
        if not isinstance(sample, AngleSample):
            raise ReplayInputError("INVALID_SAMPLE", "expected an AngleSample")
        if type(sample.frame_id) is not int or sample.frame_id < 0:
            raise ReplayInputError("INVALID_FRAME_ID", "frame IDs must be nonnegative integers")
        if not finite_number(sample.t_ms) or sample.t_ms < 0:
            raise ReplayInputError("INVALID_TIMESTAMP", "timestamps must be finite and nonnegative")
        if type(sample.continuous_from_previous) is not bool:
            raise ReplayInputError("INVALID_CONTINUITY", "continuity must be explicit boolean")
        if previous and sample.frame_id <= previous.frame_id:
            raise ReplayInputError("NONINCREASING_FRAME_ID", "frame IDs must strictly increase")
        if previous and sample.t_ms <= previous.t_ms:
            raise ReplayInputError("NONINCREASING_TIMESTAMP", "timestamps must strictly increase")
        if sample.angles_deg is None:
            if not allow_missing:
                raise ReplayInputError(
                    "MISSING_ANGLES", "missing angles are not supported for this alignment PoC"
                )
        else:
            if not isinstance(sample.angles_deg, tuple) or not sample.angles_deg:
                raise ReplayInputError("INVALID_ANGLE_VECTOR", "angle channels must be a nonempty tuple")
            if any(not finite_number(a) or not 0 <= a <= 180 for a in sample.angles_deg):
                raise ReplayInputError("INVALID_ANGLE", "arm angles must be finite degrees in [0, 180]")
            if width is not None and len(sample.angles_deg) != width:
                raise ReplayInputError("CHANNEL_MISMATCH", "angle channel count changed")
            width = len(sample.angles_deg)
        previous = sample
    if width is None:
        if type(expected_channels) is int and expected_channels > 0:
            return expected_channels
        raise ReplayInputError("NO_OBSERVATIONS", "no observed angles")
    if expected_channels is not None and width != expected_channels:
        raise ReplayInputError("CHANNEL_MISMATCH", "angle channels differ from supplied reference")
    return width


@dataclass(frozen=True)
class InputConfig:
    """Structural availability only; this does not replace P3's quality gate."""

    min_observed_samples: int = 2


@dataclass(frozen=True)
class InputReadiness:
    status: str
    reason_codes: tuple[str, ...]
    observed_count: int
    received_count: int
    config: InputConfig
    input_version: str = INPUT_VERSION


def input_readiness(
    samples: Sequence[AngleSample], expected_channels: int, config: InputConfig = InputConfig()
) -> InputReadiness:
    """No measured duration/score is returned for insufficient input."""
    if type(config.min_observed_samples) is not int or config.min_observed_samples < 1:
        raise ReplayInputError(
            "INVALID_INPUT_CONFIG", "minimum observed sample count must be positive integer"
        )
    if type(expected_channels) is not int or expected_channels < 1:
        raise ReplayInputError("INVALID_CHANNEL_CONFIG", "expected channel count must be a positive integer")
    if not samples:
        return InputReadiness("UNAVAILABLE", ("EMPTY_SEQUENCE",), 0, 0, config)
    validate_samples(samples, allow_missing=True, expected_channels=expected_channels)
    count = sum(s.angles_deg is not None for s in samples)
    reason = "NO_OBSERVATIONS" if count == 0 else "INSUFFICIENT_OBSERVATIONS"
    return InputReadiness(
        "AVAILABLE" if count >= config.min_observed_samples else "UNAVAILABLE",
        () if count >= config.min_observed_samples else (reason,),
        count,
        len(samples),
        config,
    )


def mask_received_samples(
    samples: Sequence[AngleSample], mask: Sequence[bool], *, expected_channels: int
) -> tuple[AngleSample, ...]:
    """P4-local mask indexed by received POSITION, never by sparse frame ID.

    Returns a derived immutable sequence. Original observations and timestamps stay
    unchanged; false entries become explicit missing angles, not zero or imputation.
    This is not the unresolved producer mask adapter (D-03).
    """
    if len(mask) != len(samples):
        raise ReplayInputError("MASK_LENGTH_MISMATCH", "mask must cover every received position exactly once")
    if any(type(value) is not bool for value in mask):
        raise ReplayInputError("INVALID_MASK", "mask entries must be boolean")
    validate_samples(samples, allow_missing=True, expected_channels=expected_channels)
    return tuple(
        sample if valid else replace(sample, angles_deg=None)
        for sample, valid in zip(samples, mask, strict=True)
    )
