"""Experimental window and adaptive pause methods. No production registration.

Inputs require an explicit capture-slot ledger. The original observations are
never changed. Estimated values are local to the detector and never upgrade
quality coverage. Unknown timestamps cannot be reconstructed.
"""

from __future__ import annotations

from bisect import bisect_left
from dataclasses import dataclass, replace
from statistics import median

from app.replay.angle_inputs import validate_samples


@dataclass(frozen=True)
class ResearchConfig:
    gap_fraction: float = 0.05
    gap_ms: float = 150
    window_ms: float = 300
    slope_deg_s: float = 0.8
    range_deg: float = 1.5
    min_hold_ms: float = 300
    max_estimated_fraction: float = 0.10
    version: str = "p4-window-gap-research-v1"

    def __post_init__(self):
        if self.gap_fraction not in (0.03, 0.05, 0.07, 0.10) or self.gap_ms not in (100, 150, 200, 250):
            raise ValueError("unsupported gap policy")
        if self.window_ms not in (100, 200, 300, 400):
            raise ValueError("unsupported window")
        if not 0 < self.slope_deg_s <= 5 or not 0 < self.range_deg <= 5:
            raise ValueError("invalid stability limits")
        if self.min_hold_ms != 300 or not 0 < self.max_estimated_fraction <= 0.25:
            raise ValueError("invalid hold bounds")
        if self.version != "p4-window-gap-research-v1":
            raise ValueError("unknown configuration")


@dataclass(frozen=True)
class Interval:
    start_ms: float
    end_ms: float
    estimated: bool

    @property
    def duration(self):
        return self.end_ms - self.start_ms


@dataclass(frozen=True)
class Detection:
    status: str
    duration_ms: float | None
    intervals: tuple[Interval, ...]
    longest_observed_ms: float | None
    estimated_count: int
    unresolved_ids: tuple[int, ...]
    reasons: tuple[str, ...]


def quality(samples, expected_ids):
    """Independent original-observation gate for this synthetic benchmark."""
    by_id = {s.frame_id: s for s in samples}
    valid = [by_id[i] for i in expected_ids if i in by_id and by_id[i].angles_deg is not None]
    if not expected_ids or len(valid) / len(expected_ids) < 0.8:
        return False
    if len(valid) < 30 or valid[-1].t_ms - valid[0].t_ms < 1000:
        return False
    if not samples or valid[0].t_ms - samples[0].t_ms > 250 or samples[-1].t_ms - valid[-1].t_ms > 250:
        return False
    return all(b.t_ms - a.t_ms <= 250 for a, b in zip(valid, valid[1:], strict=False))


def _reconstruct(samples, expected_ids, cfg, adaptive):
    by_id = {s.frame_id: s for s in samples}
    slots = [by_id.get(i) for i in expected_ids]
    valid = [s is not None and s.angles_deg is not None for s in slots]
    rebuilt = list(slots)
    estimated = set()
    i = 0
    while i < len(slots):
        if valid[i]:
            i += 1
            continue
        start = i
        while i < len(slots) and not valid[i]:
            i += 1
        end = i
        if (
            start < 2
            or end + 1 >= len(slots)
            or (end - start) / len(slots) >= cfg.gap_fraction
            or any(s is None for s in slots[start:end])
            or not all(valid[j] for j in (start - 2, start - 1, end, end + 1))
        ):
            continue
        pre, left, right, post = (slots[j] for j in (start - 2, start - 1, end, end + 1))
        if any(not slots[j].continuous_from_previous for j in range(start - 1, end + 2)):
            continue
        dt = right.t_ms - left.t_ms
        if max(dt, left.t_ms - pre.t_ms, post.t_ms - right.t_ms) > cfg.gap_ms:
            continue
        estimates = []
        for a, b, p, q in zip(
            left.angles_deg, right.angles_deg, pre.angles_deg, post.angles_deg, strict=True
        ):
            before = (a - p) * 1000 / (left.t_ms - pre.t_ms)
            after = (q - b) * 1000 / (post.t_ms - right.t_ms)
            slope = (b - a) * 1000 / dt
            constant_ok = abs(b - a) <= 0.5 and max(abs(before), abs(after), abs(slope)) <= 5
            linear_ok = max(abs(before - slope), abs(after - slope)) <= 15
            # Adaptive mode requires both neighbourhoods to agree more closely.
            if adaptive:
                constant_ok = constant_ok and max(abs(before), abs(after), abs(slope)) <= 2
                linear_ok = linear_ok and max(abs(before - slope), abs(after - slope)) <= 5
                if dt > cfg.min_hold_ms * 0.5:
                    constant_ok = linear_ok = False
            if not constant_ok and not linear_ok:
                break
            estimates.append((a, b, constant_ok))
        if len(estimates) != len(left.angles_deg):
            continue
        for j in range(start, end):
            s = slots[j]
            fraction = (s.t_ms - left.t_ms) / dt
            angles = tuple(a if constant else a + fraction * (b - a) for a, b, constant in estimates)
            rebuilt[j] = replace(s, angles_deg=angles)
            estimated.add(s.frame_id)
    unresolved = tuple(
        i for i, s in zip(expected_ids, rebuilt, strict=True) if s is None or s.angles_deg is None
    )
    segments, segment = [], []
    for s in rebuilt:
        if s is None or s.angles_deg is None:
            if segment:
                segments.append(segment)
                segment = []
            continue
        if segment and (not s.continuous_from_previous or s.t_ms - segment[-1].t_ms > cfg.gap_ms):
            unresolved = tuple(sorted(set(unresolved) | {s.frame_id}))
            segments.append(segment)
            segment = []
        segment.append(s)
    if segment:
        segments.append(segment)
    return segments, estimated, unresolved


def _stable(group, origin, excursions, cfg, adaptive):
    # Bounded Theil-Sen slope using at most eight evenly spaced observations.
    n = len(group)
    indices = sorted({round(i * (n - 1) / min(7, n - 1)) for i in range(min(8, n))})
    points = [group[i] for i in indices]
    for channel, excursion in enumerate(excursions):
        ys = [s.angles_deg[channel] for s in points]
        if any(not 0.1 <= (y - origin[channel]) / excursion <= 0.9 for y in ys):
            return False
        slopes = [
            (ys[j] - ys[i]) * 1000 / (points[j].t_ms - points[i].t_ms)
            for i in range(len(points))
            for j in range(i + 1, len(points))
        ]
        slope = median(slopes)
        spread = max(ys) - min(ys)
        limit = cfg.slope_deg_s
        if adaptive:
            intercepts = [
                y - slope * (s.t_ms - points[0].t_ms) / 1000 for s, y in zip(points, ys, strict=True)
            ]
            center = median(intercepts)
            noise = median(abs(v - center) for v in intercepts)
            # Noise can relax displacement, with a fixed cap. It cannot excuse
            # sustained directional motion beyond the bounded slope.
            limit = min(2.0, limit + noise * 0.5)
            range_limit = min(3.0, cfg.range_deg + 3 * noise)
        else:
            range_limit = cfg.range_deg
        if abs(slope) > limit or spread > range_limit:
            return False
    return True


def detect(samples, expected_ids, excursions, cfg=ResearchConfig(), *, adaptive=False):
    validate_samples(samples, allow_missing=True, expected_channels=len(excursions))
    expected_set = set(expected_ids) if isinstance(expected_ids, tuple) else set()
    if (
        not isinstance(expected_ids, tuple)
        or not expected_ids
        or len(expected_ids) > 5000
        or any(type(x) is not int or x < 0 for x in expected_ids)
        or any(b <= a for a, b in zip(expected_ids, expected_ids[1:], strict=False))
        or any(s.frame_id not in expected_set for s in samples)
    ):
        raise ValueError("explicit ordered capture slots required")
    if any(not 0 < x <= 180 for x in excursions):
        raise ValueError("invalid reference excursions")
    if not quality(samples, expected_ids):
        return Detection("UNAVAILABLE", None, (), None, 0, (), ("QUALITY_REJECTED",))
    observed = [s for s in samples if s.angles_deg is not None]
    origin = observed[0].angles_deg
    if any(
        max(s.angles_deg[c] for s in observed) - min(s.angles_deg[c] for s in observed) < 0.1 * x
        for c, x in enumerate(excursions)
    ):
        return Detection("UNAVAILABLE", None, (), None, 0, (), ("NO_ACTIVE_MOVEMENT",))
    segments, estimated, unresolved = _reconstruct(samples, expected_ids, cfg, adaptive)
    intervals = []
    observed_holds = []
    for group in segments:
        times = [s.t_ms for s in group]
        edges = [False] * max(0, len(group) - 1)
        for left in range(len(group)):
            right = bisect_left(times, times[left] + cfg.window_ms)
            if right >= len(group):
                break
            if right - left > 256:
                return Detection("UNAVAILABLE", None, (), None, len(estimated), unresolved, ("WINDOW_LIMIT",))
            if _stable(group[left : right + 1], origin, excursions, cfg, adaptive):
                edges[left:right] = [True] * (right - left)

        def collect(flags, output, times=times):
            start = None
            for i, good in enumerate(flags + [False]):
                if good and start is None:
                    start = i
                elif not good and start is not None:
                    if times[i] - times[start] >= cfg.min_hold_ms:
                        output.append((start, i))
                    start = None

        runs, observed_runs = [], []
        collect(edges, runs)
        collect(
            [
                edge and group[i].frame_id not in estimated and group[i + 1].frame_id not in estimated
                for i, edge in enumerate(edges)
            ],
            observed_runs,
        )
        observed_holds.extend(times[b] - times[a] for a, b in observed_runs)
        for a, b in runs:
            is_est = any(s.frame_id in estimated for s in group[a : b + 1])
            if (
                adaptive
                and is_est
                and sum(s.frame_id in estimated for s in group[a : b + 1]) / (b - a + 1)
                > cfg.max_estimated_fraction
            ):
                # The interval remains diagnostic and the full result abstains.
                unresolved = tuple(
                    sorted(
                        set(unresolved) | {s.frame_id for s in group[a : b + 1] if s.frame_id in estimated}
                    )
                )
                continue
            intervals.append(Interval(times[a], times[b], is_est))
    longest_observed = max(observed_holds, default=None)
    if unresolved:
        return Detection(
            "PARTIAL" if intervals else "UNAVAILABLE",
            None,
            tuple(intervals),
            longest_observed,
            len(estimated),
            unresolved,
            ("UNRESOLVED_GAPS",),
        )
    status = "ESTIMATED" if estimated else "MEASURED"
    return Detection(
        status,
        max((i.duration for i in intervals), default=0.0),
        tuple(intervals),
        longest_observed,
        len(estimated),
        (),
        (),
    )
