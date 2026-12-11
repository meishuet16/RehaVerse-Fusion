"""P4-internal synthetic angle inputs, NOT a shared wire or PoseSequence contract.

Geometry, quality gates and capture-slot mapping belong to P3/P1. No adapter from
their unapproved interfaces is supplied here. Samples retain original time and IDs.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class AngleSample:
    frame_id: int
    t_ms: float
    angles_deg: tuple[float, ...] | None
    # Explicit input fact, not inferred from sparse IDs or median frame cadence.
    continuous_from_previous: bool = True


def finite_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def validate_samples(
    samples: Sequence[AngleSample], *, allow_missing: bool = False, expected_channels: int | None = None
) -> int:
    """Reject malformed inputs before numerical work; return angle channel count."""
    if not samples:
        raise ValueError("empty angle sequence")
    width = None
    previous = None
    for sample in samples:
        if type(sample.frame_id) is not int or sample.frame_id < 0:
            raise ValueError("frame IDs must be nonnegative integers")
        if not finite_number(sample.t_ms) or sample.t_ms < 0:
            raise ValueError("timestamps must be finite and nonnegative")
        if type(sample.continuous_from_previous) is not bool:
            raise ValueError("continuity must be explicit boolean")
        if previous and (sample.frame_id <= previous.frame_id or sample.t_ms <= previous.t_ms):
            raise ValueError("frame IDs and timestamps must strictly increase")
        if sample.angles_deg is None:
            if not allow_missing:
                raise ValueError("missing angles are not supported for this alignment PoC")
        else:
            if not isinstance(sample.angles_deg, tuple) or not sample.angles_deg:
                raise ValueError("angle channels must be a nonempty tuple")
            if any(not finite_number(a) or not 0 <= a <= 180 for a in sample.angles_deg):
                raise ValueError("arm angles must be finite degrees in [0, 180]")
            if width is not None and len(sample.angles_deg) != width:
                raise ValueError("angle channel count changed")
            width = len(sample.angles_deg)
        previous = sample
    if width is None:
        if type(expected_channels) is int and expected_channels > 0:
            return expected_channels
        raise ValueError("no observed angles")
    if expected_channels is not None and width != expected_channels:
        raise ValueError("angle channels differ from supplied reference")
    return width
