"""Experimental original-time holds using supplied angles, not landmark geometry.

No clinical interpretation, public endpoint or shared PauseResult conversion.
Defaults are v0.2 engineering seeds and have not been calibrated on camera data.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from statistics import median

from app.replay.angle_inputs import AngleSample, finite_number, validate_samples
from app.replay.observation_policy import DEFAULT_MAX_OBSERVATION_GAP_MS


@dataclass(frozen=True)
class PauseConfig:
    max_velocity_deg_s: float = 5.0
    min_hold_ms: float = 300.0
    max_gap_ms: float = DEFAULT_MAX_OBSERVATION_GAP_MS
    interior_low: float = 0.1
    interior_high: float = 0.9
    min_active_fraction: float = 0.1
    min_observed_samples: int = 2
    config_version: str = "p4-internal-pause-config-v1"


DEFAULT_PAUSE_CONFIG = PauseConfig()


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
    duration_ms: float | None
    intervals: tuple[HoldInterval, ...]
    reason: str | None = None
    algorithm_version: str = "p4-internal-angle-pause-v2"
    config: PauseConfig = DEFAULT_PAUSE_CONFIG

    @property
    def longest_ms(self) -> float | None:
        """Compatibility alias; duration_ms is the sole stored duration."""
        return self.duration_ms

    @property
    def longest_interval(self) -> HoldInterval | None:
        # Equal-duration ties choose earliest original interval (stable max).
        if self.status != "MEASURED":
            return None
        return max(self.intervals, key=lambda interval: interval.duration_ms, default=None)

    @property
    def reason_codes(self) -> tuple[str, ...]:
        return (self.reason,) if self.reason else ()


def measure_angle_holds(
    samples: Sequence[AngleSample],
    reference_excursions_deg: tuple[float, ...],
    config: PauseConfig = DEFAULT_PAUSE_CONFIG,
) -> AnglePause:
    """Longest interior hold on original timestamps; zero only with full observation.

    Any missing sample/explicit gap/large time gap withholds the total result.
    Qualifying intervals in observed segments remain as diagnostic candidates, not
    proof of full coverage. Gaps always split intervals. Malformed input raises.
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
    if not finite_number(config.min_active_fraction) or not 0 < config.min_active_fraction <= 1:
        raise ValueError("minimum active fraction must lie in (0, 1]")
    if type(config.min_observed_samples) is not int or config.min_observed_samples < 2:
        raise ValueError("minimum observed sample count must be an integer >=2")
    if config.config_version != "p4-internal-pause-config-v1":
        raise ValueError("unsupported pause configuration version")
    if len(reference_excursions_deg) != channels or any(
        not finite_number(v) or not 0 < v <= 180 for v in reference_excursions_deg
    ):
        raise ValueError("one positive finite reference excursion per angle channel required")

    def unavailable(reason: str) -> AnglePause:
        return AnglePause("UNAVAILABLE", None, (), reason, config=config)

    if len(samples) < config.min_observed_samples:
        return unavailable("INSUFFICIENT_DATA")
    observed = [sample for sample in samples if sample.angles_deg is not None]
    missing = len(observed) != len(samples)
    if not observed:
        return unavailable("MISSING_OBSERVATIONS")
    if len(observed) < config.min_observed_samples:
        return unavailable("INSUFFICIENT_DATA")
    discontinuous = any(
        not b.continuous_from_previous or b.t_ms - a.t_ms > config.max_gap_ms
        for a, b in zip(samples, samples[1:], strict=False)
    )
    origin = observed[0].angles_deg
    assert origin is not None
    angles = [s.angles_deg for s in observed]
    # Measured excursion is used only for motion sufficiency, not shared range features.
    if any(
        max(a[c] for a in angles) - min(a[c] for a in angles) < config.min_active_fraction * excursion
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
        if (
            a.angles_deg is None
            or b.angles_deg is None
            or not b.continuous_from_previous
            or b.t_ms - a.t_ms > config.max_gap_ms
        ):
            finish()
            start = end = None
            continue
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
    if missing or discontinuous:
        return AnglePause(
            "UNAVAILABLE",
            None,
            tuple(intervals),
            "MISSING_OBSERVATIONS" if missing else "DISCONTINUOUS_OBSERVATIONS",
            config=config,
        )
    return AnglePause(
        "MEASURED", max((i.duration_ms for i in intervals), default=0.0), tuple(intervals), config=config
    )
