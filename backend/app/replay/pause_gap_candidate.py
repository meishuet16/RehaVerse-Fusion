"""Experimental gap-aware pause estimation. Never used by production orchestration.

Expected capture-slot IDs must be supplied explicitly. Sparse IDs alone cannot
establish missing slots. Only timestamped missing observations can be estimated.
"""

from collections.abc import Sequence
from dataclasses import dataclass, replace

from app.replay.angle_inputs import AngleSample, finite_number, validate_samples
from app.replay.angle_pause import DEFAULT_PAUSE_CONFIG, HoldInterval, measure_angle_holds


@dataclass(frozen=True)
class GapConfig:
    max_gap_ms: float = 150
    stable_delta_deg: float = 0.5
    stable_velocity_deg_s: float = 5
    slope_tolerance_deg_s: float = 15
    version: str = "p4-experimental-gap-v1"

    def __post_init__(self):
        values = (
            self.max_gap_ms,
            self.stable_delta_deg,
            self.stable_velocity_deg_s,
            self.slope_tolerance_deg_s,
        )
        if any(not finite_number(v) or v <= 0 for v in values):
            raise ValueError("gap bounds must be positive finite numbers")
        if self.version != "p4-experimental-gap-v1":
            raise ValueError("unsupported gap configuration")


@dataclass(frozen=True)
class Estimate:
    frame_id: int
    t_ms: float
    angles_deg: tuple[float, ...]
    method: str


@dataclass(frozen=True)
class GapHold:
    interval: HoldInterval
    estimated: bool


@dataclass(frozen=True)
class GapResult:
    status: str
    duration_ms: float | None
    holds: tuple[GapHold, ...]
    estimates: tuple[Estimate, ...]
    observed_fraction: float
    expected_slots: int
    unresolved_ids: tuple[int, ...]
    reason: str | None


def measure_gap_candidate(
    samples: Sequence[AngleSample],
    expected_frame_ids: tuple[int, ...],
    excursions: tuple[float, ...],
    config: GapConfig = GapConfig(),
) -> GapResult:
    """Estimate short supported interior gaps without extrapolation or reference angles.

    PARTIAL holds are diagnostic only. ESTIMATED duration is never a measured
    duration. The strict baseline remains the production default.
    """
    validate_samples(samples, allow_missing=True, expected_channels=len(excursions))
    if (
        not isinstance(expected_frame_ids, tuple)
        or not expected_frame_ids
        or len(expected_frame_ids) > 5000
        or any(type(i) is not int or i < 0 for i in expected_frame_ids)
        or any(b <= a for a, b in zip(expected_frame_ids, expected_frame_ids[1:], strict=False))
    ):
        raise ValueError("explicit ordered expected frame IDs required")
    positions = {frame_id: i for i, frame_id in enumerate(expected_frame_ids)}
    if any(s.frame_id not in positions for s in samples):
        raise ValueError("received frame ID absent from expected slots")
    if any(not finite_number(v) or not 0 < v <= 180 for v in excursions):
        raise ValueError("positive reference excursions required")
    by_id = {s.frame_id: s for s in samples}
    slots = [by_id.get(i) for i in expected_frame_ids]
    valid = [s is not None and s.angles_deg is not None for s in slots]
    coverage = sum(valid) / len(slots)
    if coverage < 0.8:
        return GapResult(
            "UNAVAILABLE",
            None,
            (),
            (),
            coverage,
            len(slots),
            tuple(i for i, ok in zip(expected_frame_ids, valid, strict=True) if not ok),
            "LOW_COVERAGE",
        )

    estimates: list[Estimate] = []
    reconstructed = list(slots)
    n = len(slots)
    i = 0
    while i < n:
        if valid[i]:
            i += 1
            continue
        start = i
        while i < n and not valid[i]:
            i += 1
        end = i
        # Absent slots have no recorded timestamp and cannot be reconstructed.
        if (
            start < 2
            or end + 1 >= n
            or (end - start) / n >= 0.05
            or any(s is None for s in slots[start:end])
            or not all(valid[j] for j in (start - 2, start - 1, end, end + 1))
        ):
            continue
        left, right = slots[start - 1], slots[end]
        before, after = slots[start - 2], slots[end + 1]
        assert left and right and before and after
        if any(not slots[j].continuous_from_previous for j in range(start - 1, end + 2)):
            continue
        dt = right.t_ms - left.t_ms
        if max(dt, left.t_ms - before.t_ms, after.t_ms - right.t_ms) > config.max_gap_ms:
            continue
        assert left.angles_deg and right.angles_deg and before.angles_deg and after.angles_deg
        methods = []
        for a, b, p, q in zip(
            left.angles_deg, right.angles_deg, before.angles_deg, after.angles_deg, strict=True
        ):
            v_before = (a - p) * 1000 / (left.t_ms - before.t_ms)
            v_after = (q - b) * 1000 / (after.t_ms - right.t_ms)
            v_gap = (b - a) * 1000 / dt
            if (
                abs(b - a) <= config.stable_delta_deg
                and max(abs(v_before), abs(v_after), abs(v_gap)) <= config.stable_velocity_deg_s
            ):
                methods.append("CONSTANT")
            elif max(abs(v_before - v_gap), abs(v_after - v_gap)) <= config.slope_tolerance_deg_s:
                methods.append("LINEAR")
            else:
                break
        if len(methods) != len(excursions):
            continue
        for j in range(start, end):
            sample = slots[j]
            assert sample is not None
            fraction = (sample.t_ms - left.t_ms) / dt
            angles = tuple(
                a if method == "CONSTANT" else a + fraction * (b - a)
                for a, b, method in zip(left.angles_deg, right.angles_deg, methods, strict=True)
            )
            estimates.append(Estimate(sample.frame_id, sample.t_ms, angles, "/".join(methods)))
            reconstructed[j] = replace(sample, angles_deg=angles)

    unresolved = tuple(
        expected_frame_ids[j] for j, s in enumerate(reconstructed) if s is None or s.angles_deg is None
    )
    timeline = []
    interrupted = False
    for sample in reconstructed:
        if sample is None or sample.angles_deg is None:
            interrupted = True
            continue
        timeline.append(replace(sample, continuous_from_previous=False) if interrupted else sample)
        interrupted = False
    if not timeline:
        return GapResult(
            "UNAVAILABLE", None, (), tuple(estimates), coverage, n, unresolved, "NO_OBSERVATIONS"
        )
    strict_config = replace(DEFAULT_PAUSE_CONFIG, max_gap_ms=config.max_gap_ms)
    measured = measure_angle_holds(timeline, excursions, strict_config)
    estimate_ids = {e.frame_id for e in estimates}
    holds = tuple(
        GapHold(h, any(h.start_frame_id <= k <= h.end_frame_id for k in estimate_ids))
        for h in measured.intervals
    )
    if unresolved or measured.status != "MEASURED":
        return GapResult(
            "PARTIAL" if holds else "UNAVAILABLE",
            None,
            holds,
            tuple(estimates),
            coverage,
            n,
            unresolved,
            measured.reason or "UNRESOLVED_GAPS",
        )
    return GapResult(
        "ESTIMATED" if estimates else "MEASURED",
        measured.duration_ms,
        holds,
        tuple(estimates),
        coverage,
        n,
        (),
        None,
    )
