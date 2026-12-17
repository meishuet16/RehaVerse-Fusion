"""Research-only M6. Explicit expected IDs must come from a trusted ledger."""

from bisect import bisect_left
from dataclasses import dataclass, replace
from statistics import median

from app.replay.angle_inputs import finite_number, validate_samples
from app.replay.pause_research import Interval, ResearchConfig, _stable, quality

BASE = ResearchConfig(gap_ms=100)


@dataclass(frozen=True)
class Result:
    status: str
    duration_ms: float | None
    observed: tuple
    inferred: tuple
    estimated_ids: tuple
    gaps: tuple
    reasons: tuple

    @property
    def longest_observed_ms(self):
        return max((h.duration for h in self.observed), default=None)


def gap_limit(slots, start, end, k):
    periods = []
    for i in range(max(1, start - 4), min(len(slots), end + 5)):
        a, b = slots[i - 1 : i + 1]
        if a and b and a.angles_deg and b.angles_deg and b.continuous_from_previous:
            periods.append(b.t_ms - a.t_ms)
    if len(periods) < 4:
        return None
    period = median(periods)
    if any(abs(p - period) > period * 0.5 for p in periods):
        return None
    return min(250, max(100, k * period))


def runs(slots):
    i = 0
    while i < len(slots):
        if slots[i] and slots[i].angles_deg:
            i += 1
            continue
        start = i
        while i < len(slots) and not (slots[i] and slots[i].angles_deg):
            i += 1
        yield start, i


def rebuild(slots, k):
    out = list(slots)
    estimates = set()
    for start, end in runs(slots):
        if start < 2 or end + 1 >= len(slots) or (end - start) / len(slots) >= 0.05:
            continue
        region = slots[start - 2 : end + 2]
        if not all(region) or not all(s.continuous_from_previous for s in region[1:]):
            continue
        pre, a, b, post = region[0], region[1], region[-2], region[-1]
        if not pre.angles_deg or not post.angles_deg:
            continue
        limit = gap_limit(slots, start, end, k)
        dt = b.t_ms - a.t_ms
        if not limit or max(dt, a.t_ms - pre.t_ms, post.t_ms - b.t_ms) > limit:
            continue
        changes = []
        for p, x, y, q in zip(pre.angles_deg, a.angles_deg, b.angles_deg, post.angles_deg, strict=True):
            before = (x - p) * 1000 / (a.t_ms - pre.t_ms)
            after = (q - y) * 1000 / (post.t_ms - b.t_ms)
            slope = (y - x) * 1000 / dt
            if abs(x - y) <= 0.5 and max(abs(before), abs(after), abs(slope)) <= 5:
                changes.append(0)
            elif max(abs(before - slope), abs(after - slope)) <= 15:
                changes.append(y - x)
            else:
                break
        if len(changes) != len(a.angles_deg):
            continue
        for j in range(start, end):
            s = slots[j]
            out[j] = replace(
                s,
                angles_deg=tuple(
                    x + d * (s.t_ms - a.t_ms) / dt for x, d in zip(a.angles_deg, changes, strict=True)
                ),
            )
            estimates.add(s.frame_id)
    return out, estimates


def segments(slots):
    group = []
    for s in slots:
        if (
            not s
            or not s.angles_deg
            or not s.continuous_from_previous
            or (group and s.t_ms - group[-1].t_ms > 250)
        ):
            if group:
                yield group
            group = []
        if s and s.angles_deg:
            group.append(s)
    if group:
        yield group


def holds(slots, origin, excursions, estimates):
    for group in segments(slots):
        times = [s.t_ms for s in group]
        spans = []
        for i, t in enumerate(times):
            j = bisect_left(times, t + 300)
            if j >= len(times):
                break
            if _stable(group[i : j + 1], origin, excursions, BASE, False):
                if spans and i <= spans[-1][1]:
                    spans[-1][1] = j
                else:
                    spans.append([i, j])
        for i, j in spans:
            yield Interval(times[i], times[j], any(s.frame_id in estimates for s in group[i : j + 1]))


def detect(samples, ids, excursions, *, gate, k, variant="C"):
    if type(k) is not int or k not in (2, 3, 4) or variant not in ("A", "B", "C"):
        raise ValueError("invalid research configuration")
    if not excursions or any(not finite_number(v) or not 0 < v <= 180 for v in excursions):
        raise ValueError("invalid excursions")
    validate_samples(samples, allow_missing=True, expected_channels=len(excursions))
    if (
        not isinstance(ids, tuple)
        or not 0 < len(ids) <= 5000
        or any(type(i) is not int or i < 0 for i in ids)
        or tuple(sorted(set(ids))) != ids
        or not set(s.frame_id for s in samples).issubset(ids)
    ):
        raise ValueError("invalid expected schedule")
    if gate is not True or not quality(samples, ids):
        return Result("UNAVAILABLE", None, (), (), (), (), ("QUALITY_REJECTED",))
    by_id = {s.frame_id: s for s in samples}
    slots = [by_id.get(i) for i in ids]
    valid = [s.angles_deg for s in samples if s.angles_deg]
    if any(
        max(col) - min(col) < 0.1 * x for col, x in zip(zip(*valid, strict=True), excursions, strict=True)
    ):
        return Result("UNAVAILABLE", None, (), (), (), (), ("NO_ACTIVE_MOVEMENT",))
    observed = tuple(holds(slots, valid[0], excursions, set())) if variant != "A" else ()
    rebuilt, est = rebuild(slots, k)
    inferred = tuple(holds(rebuilt, valid[0], excursions, est))
    if variant == "A":
        observed = tuple(h for h in inferred if not h.estimated)
    gaps = [(ids[a], ids[b - 1]) for a, b in runs(rebuilt)]
    gaps.extend(
        (a.frame_id, b.frame_id)
        for a, b in zip(samples, samples[1:], strict=False)
        if not b.continuous_from_previous or b.t_ms - a.t_ms > 250
    )
    reasons = ["UNRESOLVED"] if gaps else []
    if variant == "C":
        for h in inferred:
            if not h.estimated:
                continue
            support = max(
                (min(o.end_ms, h.end_ms) - max(o.start_ms, h.start_ms) for o in observed), default=0
            )
            exposure = sum(
                b.t_ms - a.t_ms
                for a, b in zip(samples, samples[1:], strict=False)
                if h.start_ms <= a.t_ms < b.t_ms <= h.end_ms and (a.frame_id in est or b.frame_id in est)
            )
            if support < 300 or exposure > h.duration * 0.2:
                reasons.append("HIDDEN_MOTION_OR_WEAK_SUPPORT")
                gaps.extend(
                    (s.frame_id, s.frame_id)
                    for s in samples
                    if s.frame_id in est and h.start_ms <= s.t_ms <= h.end_ms
                )
    if reasons:
        status = "PARTIAL" if observed or (variant != "C" and inferred) else "UNAVAILABLE"
        duration = None
    else:
        status = "ESTIMATED" if est else "MEASURED"
        duration = max((h.duration for h in inferred), default=0.0)
    return Result(
        status,
        duration,
        observed,
        inferred,
        tuple(sorted(est)),
        tuple(gaps),
        tuple(reasons or (["RECONSTRUCTED"] if est else [])),
    )
