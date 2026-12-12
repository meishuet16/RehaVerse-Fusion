"""Offline A3 comparison on P2-assigned outer folds. Keep per-trial rows local."""

import math
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from app.perception.features import _angle_degrees, _quantile, _vector
from app.perception.reasoning import infer_m07_crisp, infer_m07_fuzzy


@dataclass(frozen=True)
class Episode:
    key: str
    subject: str
    fold: int
    label: int
    # P95-P05 in degrees by anatomical side, P95 absolute tilt in degrees.
    left: float | None
    right: float | None
    lean: float | None
    exclusion: str | None = None

    def geometry(self) -> tuple[float, float, float] | None:
        if self.exclusion or self.left is None or self.right is None or self.lean is None:
            return None
        values = self.left, self.right, self.lean
        return values if all(math.isfinite(x) and 0 <= x <= 180 for x in values) else None


def raw_geometry(
    frames: Sequence[Mapping[int, Sequence[float]]],
    *,
    joints: Mapping[str, tuple[int, int, int]],
    vertical: tuple[float, float, float],
) -> tuple[float, float, float] | None:
    """Use P2-verified native shoulder, elbow, hip IDs and axes on eligible original samples."""
    if set(joints) != {"LEFT", "RIGHT"} or len({i for ids in joints.values() for i in ids}) != 6:
        raise ValueError("Expected six distinct bilateral joint IDs")
    if len(vertical) != 3 or not all(map(math.isfinite, vertical)) or math.hypot(*vertical) <= 1e-12:
        raise ValueError("A verified vertical is required")
    if len(frames) < 2:
        return None
    sides = (joints["LEFT"], joints["RIGHT"])
    arms: tuple[list[float], list[float]] = ([], [])
    tilts = []
    for frame in frames:
        for ids in sides:
            for i in ids:
                if i not in frame or len(frame[i]) != 3 or not all(map(math.isfinite, frame[i])):
                    return None
        down = tuple(sum(frame[h][i] - frame[s][i] for s, _, h in sides) / 2 for i in range(3))
        tilt = _angle_degrees(tuple(-v for v in down), vertical)
        if tilt is None:
            return None
        tilts.append(tilt)
        for samples, (shoulder, elbow, _) in zip(arms, sides, strict=True):
            angle = _angle_degrees(_vector(frame[shoulder], frame[elbow]), down)
            if angle is None:
                return None
            samples.append(angle)

    def excursion(values: list[float]) -> float:
        low, high = _quantile(values, 0.05), _quantile(values, 0.95)
        assert low is not None and high is not None
        return high - low

    lean = _quantile(tilts, 0.95)
    assert lean is not None
    return excursion(arms[0]), excursion(arms[1]), lean


def _summary(rows: list[dict]) -> dict:
    assessed = [row for row in rows if not row["reason"]]
    correct = [row for row in assessed if row["label"] == 0]
    suboptimal = [row for row in assessed if row["label"] == 1]
    summary = {
        "attempted": len(rows),
        "assessed": len(assessed),
        "coverage": len(assessed) / len(rows) if rows else None,
        "exclusions": dict(Counter(row["reason"] for row in rows if row["reason"])),
        "correct": len(correct),
        "suboptimal": len(suboptimal),
    }
    for method in ("fuzzy", "crisp"):
        false_flags = sum(row[method] != "LOW" for row in correct)
        misses = sum(row[method] == "LOW" for row in suboptimal)
        summary[method] = {
            "false_flags": false_flags,
            "false_flag_rate": false_flags / len(correct) if correct else None,
            "misses": misses,
            "miss_rate": misses / len(suboptimal) if suboptimal else None,
        }
    return summary


def compare_m07(episodes: list[Episode]) -> tuple[dict, list[dict]]:
    """Use fixed configuration, no tuning. Return aggregates and restricted audit rows separately."""
    subjects = {}
    keys = set()
    for episode in episodes:
        if not episode.key or not episode.subject or episode.key in keys or episode.label not in (0, 1):
            raise ValueError("Invalid episode identity, duplicate key or non-binary label")
        keys.add(episode.key)
        if subjects.setdefault(episode.subject, episode.fold) != episode.fold:
            raise ValueError("A subject crosses outer folds")
    folds = sorted(set(subjects.values()))
    if len(folds) < 2:
        raise ValueError("Need at least two subject folds")
    rows = []
    summaries = {}
    for fold in folds:
        training = {
            e.key: values
            for e in episodes
            if e.fold != fold and e.label == 0 and (values := e.geometry()) is not None
        }

        def distance(key: str, pool=training) -> tuple[float, str]:
            return math.fsum(math.dist(pool[key], other) for other in pool.values()), key

        reference = min(training, key=distance, default=None)
        held_out = []
        for e in episodes:
            if e.fold != fold:
                continue
            values = e.geometry()
            reason = e.exclusion
            if values is None:
                reason = reason or "INVALID_GEOMETRY"
            elif reference is None:
                reason = "NO_TRAINING_REFERENCE"
            deficit = lean = None
            if values is not None and reference is not None:
                left, right, _ = training[reference]
                deficit = max(0.0, left - values[0], right - values[1])
                lean = values[2]
            fuzzy = infer_m07_fuzzy(deficit, lean)
            crisp = infer_m07_crisp(deficit, lean)
            if fuzzy.priority is None or crisp.priority is None:
                reason = reason or "RULE_UNAVAILABLE"
            held_out.append(
                {
                    "key": e.key,
                    "fold": fold,
                    "reference": reference,
                    "label": e.label,
                    "reason": reason,
                    "range_deficit_deg": deficit,
                    "trunk_lean_deg": lean,
                    "fuzzy": fuzzy.priority,
                    "crisp": crisp.priority,
                    "rules": [r.rule_id for r in fuzzy.fired_rules],
                }
            )
        summaries[fold] = _summary(held_out)
        rows.extend(held_out)
    return {
        "task": "UIPRMD_M07_RULE_COMPARISON",
        "fuzzy_version": infer_m07_fuzzy(None, None).rule_version,
        "crisp_version": infer_m07_crisp(None, None).rule_version,
        "folds": summaries,
        "overall": _summary(rows),
    }, rows
