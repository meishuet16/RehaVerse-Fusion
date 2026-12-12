"""Experimental window-slope candidate; never selected by production orchestration."""

import math
from bisect import bisect_left
from dataclasses import dataclass

from app.replay.angle_pause import measure_angle_holds


@dataclass(frozen=True)
class WindowConfig:
    window_ms: float = 500
    max_slope_deg_s: float = 0.5
    max_range_deg: float = 1.2
    min_hold_ms: float = 300
    max_source_samples: int = 5000
    version: str = "p4-experimental-window-slope-v1"

    def __post_init__(self):
        if any(
            type(v) not in (int, float) or not math.isfinite(v) or v <= 0
            for v in (self.window_ms, self.max_slope_deg_s, self.max_range_deg, self.min_hold_ms)
        ):
            raise ValueError("candidate bounds must be positive finite numbers")
        if self.window_ms < self.min_hold_ms or self.window_ms > 2000:
            raise ValueError("candidate window must cover hold threshold and stay bounded")
        if type(self.max_source_samples) is not int or not 2 <= self.max_source_samples <= 5000:
            raise ValueError("candidate hard cap is 5000 observations")
        if self.version != "p4-experimental-window-slope-v1":
            raise ValueError("unknown candidate version")


def candidate_pause(samples, excursions, config=WindowConfig()):
    if len(samples) > config.max_source_samples:
        return {"status": "UNAVAILABLE", "duration_ms": None, "intervals": [], "reason": "SOURCE_LIMIT"}
    baseline = measure_angle_holds(samples, excursions)
    if baseline.status != "MEASURED":
        return {"status": "UNAVAILABLE", "duration_ms": None, "intervals": [], "reason": baseline.reason}
    edges = [False] * max(0, len(samples) - 1)
    times = [s.t_ms for s in samples]
    origin = samples[0].angles_deg
    for left in range(len(samples)):
        right = bisect_left(times, times[left] + config.window_ms)
        if right >= len(samples):
            break
        if right - left > 256:
            return {
                "status": "UNAVAILABLE",
                "duration_ms": None,
                "intervals": [],
                "reason": "WINDOW_DENSITY_LIMIT",
            }
        group = samples[left : right + 1]
        stable = True
        for channel, excursion in enumerate(excursions):
            ys = [s.angles_deg[channel] for s in group]
            xs = [(s.t_ms - times[left]) / 1000 for s in group]
            # Original observed samples only: no resampling, filtered timestamps or missing edges.
            xm = sum(xs) / len(xs)
            ym = sum(ys) / len(ys)
            denominator = sum((x - xm) ** 2 for x in xs)
            slope = sum((x - xm) * (y - ym) for x, y in zip(xs, ys, strict=True)) / denominator
            progress = [(y - origin[channel]) / excursion for y in ys]
            if (
                abs(slope) > config.max_slope_deg_s
                or max(ys) - min(ys) > config.max_range_deg
                or min(progress) < 0.1
                or max(progress) > 0.9
            ):
                stable = False
                break
        if stable:
            for i in range(left, right):
                edges[i] = True
    intervals = []
    start = None
    for i, valid in enumerate(edges + [False]):
        if valid and start is None:
            start = i
        if not valid and start is not None:
            if times[i] - times[start] >= config.min_hold_ms:
                intervals.append(
                    {
                        "start_id": samples[start].frame_id,
                        "end_id": samples[i].frame_id,
                        "start_ms": times[start],
                        "end_ms": times[i],
                    }
                )
            start = None
    return {
        "status": "MEASURED",
        "duration_ms": max((v["end_ms"] - v["start_ms"] for v in intervals), default=0),
        "intervals": intervals,
        "reason": None,
    }
