"""Offline A3 comparison on P2-assigned outer folds. Keep per-trial rows local."""

import hashlib
import math
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from app.perception.features import _angle_degrees, _quantile, _vector
from app.perception.reasoning import infer_m07_crisp, infer_m07_fuzzy

ACTIVE_SIDE = {f"s{i:02d}": "LEFT" if i in (7, 10) else "RIGHT" for i in range(1, 11)}
GEOMETRY_VERSION = "uiprmd-m07-active-side-chest-waist-p95-v1"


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
    active_side: str | None = None

    def geometry(self) -> tuple[float, float, float] | None:
        if self.exclusion or self.left is None or self.right is None or self.lean is None:
            return None
        values = self.left, self.right, self.lean
        return values if all(math.isfinite(x) and 0 <= x <= 180 for x in values) else None

    def study_geometry(self) -> tuple[float, float] | None:
        """Select the declared anatomical side without consulting observed excursion."""
        side = ACTIVE_SIDE.get(self.subject)
        if self.active_side is not None:
            if side is not None and self.active_side != side:
                raise ValueError("Active side conflicts with the fixed subject protocol")
            side = self.active_side
        if side not in ("LEFT", "RIGHT") or self.exclusion:
            return None
        arm = self.left if side == "LEFT" else self.right
        if arm is None or self.lean is None:
            return None
        if any(not math.isfinite(v) or not 0 <= v <= 180 for v in (arm, self.lean)):
            return None
        return arm, self.lean


def kinect_geometry(
    world_frames: Sequence[Sequence[Sequence[float]]],
    subject: str,
    *,
    vertical: tuple[float, float, float],
) -> tuple[float, float] | None:
    """Consume P2 author_positions output in original frames with an explicit vertical.

    Version v1 follows the author reconstruction and +Y display convention when
    supplied by the caller. Gravity calibration is not established by that choice.
    """
    if subject not in ACTIVE_SIDE:
        raise ValueError("Unknown m07 subject")
    if len(vertical) != 3 or not all(map(math.isfinite, vertical)) or math.hypot(*vertical) <= 1e-12:
        raise ValueError("Supply an explicit finite, nonzero vertical")
    if len(world_frames) < 2:
        return None
    shoulder, elbow = (7, 8) if ACTIVE_SIDE[subject] == "LEFT" else (11, 12)
    angles, tilts = [], []
    for points in world_frames:
        if len(points) != 22:
            return None
        if any(len(point) != 3 or not all(map(math.isfinite, point)) for point in points):
            return None
        down = _vector(points[2], points[0])
        angle = _angle_degrees(_vector(points[shoulder], points[elbow]), down)
        lean = _angle_degrees(tuple(-v for v in down), vertical)
        if angle is None or lean is None:
            return None
        angles.append(angle)
        tilts.append(lean)
    low, high = _quantile(angles, 0.05), _quantile(angles, 0.95)
    lean = _quantile(tilts, 0.95)
    assert low is not None and high is not None and lean is not None
    return high - low, lean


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
        "attempted_correct": sum(row["label"] == 0 for row in rows),
        "attempted_suboptimal": sum(row["label"] == 1 for row in rows),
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
        if (
            not episode.key
            or not episode.subject
            or episode.key in keys
            or type(episode.label) is not int
            or episode.label not in (0, 1)
            or type(episode.fold) is not int
            or episode.fold < 0
        ):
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
            if e.fold != fold and e.label == 0 and (values := e.study_geometry()) is not None
        }

        def distance(key: str, pool=training) -> tuple[float, str]:
            return math.fsum(math.dist(pool[key], other) for other in pool.values()), key

        reference = min(training, key=distance, default=None)
        held_out = []
        for e in episodes:
            if e.fold != fold:
                continue
            values = e.study_geometry()
            reason = e.exclusion
            if values is None:
                reason = reason or "INVALID_GEOMETRY"
            elif reference is None:
                reason = "NO_TRAINING_REFERENCE"
            deficit = lean = None
            if values is not None and reference is not None:
                reference_range, _ = training[reference]
                deficit = max(0.0, reference_range - values[0])
                lean = values[1]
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
                    "active_side": ACTIVE_SIDE.get(e.subject, e.active_side),
                }
            )
        summaries[fold] = _summary(held_out)
        rows.extend(held_out)
    return {
        "task": "UIPRMD_M07_RULE_COMPARISON",
        "geometry_version": GEOMETRY_VERSION,
        "reference_selection": "training-correct-medoid-active-excursion-absolute-lean-key-tie",
        "tuning_budget": 0,
        "config_sha256": {
            name: hashlib.sha256((Path(__file__).with_name("configs") / name).read_bytes()).hexdigest()
            for name in ("fuzzy_rules_default.json", "crisp_thresholds.json")
        },
        "fuzzy_version": infer_m07_fuzzy(None, None).rule_version,
        "crisp_version": infer_m07_crisp(None, None).rule_version,
        "folds": summaries,
        "overall": _summary(rows),
    }, rows
