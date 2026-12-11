"""Experimental original-time holds using supplied angles, not landmark geometry.

No clinical interpretation, public endpoint or shared PauseResult conversion.
Defaults are v0.2 engineering seeds and have not been calibrated on camera data.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from statistics import median

from app.replay.angle_inputs import AngleSample, finite_number, validate_samples


@dataclass(frozen=True)
class PauseConfig:
    max_velocity_deg_s: float = 5.0
    min_hold_ms: float = 300.0
    max_gap_ms: float = 250.0
    interior_low: float = 0.1
    interior_high: float = 0.9


@dataclass(frozen=True)
class HoldInterval:
    start_frame_id: int
    end_frame_id: int
    start_ms: float
    end_ms: float

    @property
    def duration_ms(self) -> float:
        return self.end_ms - self.start_ms


@dataclass(frozen=True)
class AnglePause:
    status: str
    longest_ms: float | None
    intervals: tuple[HoldInterval, ...]
    reason: str | None = None
    algorithm_version: str = "p4-internal-angle-pause-v1"
    config: PauseConfig = PauseConfig()


def measure_angle_holds(
    samples: Sequence[AngleSample],
    reference_excursions_deg: tuple[float, ...],
    config: PauseConfig = PauseConfig(),
) -> AnglePause:
    """Longest interior hold on original timestamps; zero only with full observation.

    Any missing sample/explicit gap/large time gap conservatively withholds the total
    pause result. That PoC policy avoids reporting an unobserved pause as zero; the
    final coverage/abstention policy awaits P1/P3 review. Malformed input raises.
    """
    channels = validate_samples(samples, allow_missing=True, expected_channels=len(reference_excursions_deg))
    numeric = (config.max_velocity_deg_s, config.min_hold_ms, config.max_gap_ms)
    if any(not finite_number(v) or v <= 0 for v in numeric):
        raise ValueError("velocity, minimum hold and maximum gap must be positive finite values")
    if not (
        finite_number(config.interior_low)
        and finite_number(config.interior_high)
        and 0 < config.interior_low < config.interior_high < 1
    ):
        raise ValueError("interior bounds must lie strictly inside (0, 1)")
    if len(reference_excursions_deg) != channels or any(
        not finite_number(v) or not 0 < v <= 180 for v in reference_excursions_deg
    ):
        raise ValueError("one positive finite reference excursion per angle channel required")

    def unavailable(reason: str) -> AnglePause:
        return AnglePause("UNAVAILABLE", None, (), reason, config=config)

    if len(samples) < 2:
        return unavailable("INSUFFICIENT_DATA")
    if any(s.angles_deg is None for s in samples):
        return unavailable("MISSING_OBSERVATIONS")
    if any(
        not b.continuous_from_previous or b.t_ms - a.t_ms > config.max_gap_ms
        for a, b in zip(samples, samples[1:], strict=False)
    ):
        return unavailable("DISCONTINUOUS_OBSERVATIONS")
    origin = samples[0].angles_deg
    assert origin is not None
    angles = [s.angles_deg for s in samples]
    # Measured excursion is used only for motion sufficiency, not shared range features.
    if any(
        max(a[c] for a in angles) - min(a[c] for a in angles) < 0.1 * excursion
        for c, excursion in enumerate(reference_excursions_deg)
    ):
        return unavailable("NO_ACTIVE_MOVEMENT")

    def interior(sample: AngleSample) -> bool:
        assert sample.angles_deg is not None
        progress = median(
            (a - start) / excursion
            for a, start, excursion in zip(sample.angles_deg, origin, reference_excursions_deg, strict=True)
        )
        return config.interior_low <= progress <= config.interior_high

    intervals = []
    start = end = None

    def finish() -> None:
        if start is not None and end is not None and end.t_ms - start.t_ms >= config.min_hold_ms:
            intervals.append(HoldInterval(start.frame_id, end.frame_id, start.t_ms, end.t_ms))

    for a, b in zip(samples, samples[1:], strict=False):
        assert a.angles_deg is not None and b.angles_deg is not None
        dt_s = (b.t_ms - a.t_ms) / 1000
        slow = all(
            abs(y - x) / dt_s <= config.max_velocity_deg_s
            for x, y in zip(a.angles_deg, b.angles_deg, strict=True)
        )
        if interior(a) and interior(b) and slow:
            if start is None:
                start = a
            end = b
        else:
            finish()
            start = end = None
    finish()
    return AnglePause(
        "MEASURED", max((i.duration_ms for i in intervals), default=0.0), tuple(intervals), config=config
    )
