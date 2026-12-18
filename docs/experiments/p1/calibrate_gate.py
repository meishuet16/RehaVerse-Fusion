"""P1 quality-gate calibration on SYNTHETIC fixtures (run from repo root: backend on PYTHONPATH).

Purpose: logic and sensitivity evidence for the P3 gate, not an empirical accuracy claim.
Ground truth is independent of the gate's visibility rule: it uses the known true arm angle
and the simulated landmark error, then asks whether a downstream analyst could trust the slot.
"""
from __future__ import annotations

import dataclasses
import json
import math
import random
import sys
from pathlib import Path

from app.contracts.models import ExerciseId, Landmark, PoseFrame, PoseSequence, QualityStatus, SequenceSource
from app.perception import validate_sequence
from app.perception.config import default_quality_config

FPS = 30
ANGLE_TOL_DEG = 10.0  # a slot is "trustworthy" if arm angle error <= this
TRUE_RATIO = 0.8      # protocol default, reused for ground truth
MAX_GAP_MS = 250.0


def true_angles(reps: int) -> list[float]:
    one = [float(a) for a in list(range(0, 91, 3)) + list(range(87, -1, -3))]
    return one * reps


def build(angles, states, rng):
    """states[i] in {good, degraded, missing, out_of_frame}. Returns (sequence, trustworthy flags)."""
    frames, trust = [], []
    for i, ang in enumerate(angles):
        t = i * 1000 / FPS
        st = states[i]
        if st == "missing":
            frames.append(PoseFrame(frame_index=i, t_ms=t, landmarks=[], detected=False))
            trust.append(False)
            continue
        sigma, vis = (0.01, rng.uniform(0.8, 1.0)) if st == "good" else (0.08, rng.uniform(0.25, 0.75))
        r = math.radians(ang)
        pts = {
            11: (-0.2, 0), 12: (0.2, 0),
            13: (-0.2 - math.sin(r), math.cos(r)), 14: (0.2 + math.sin(r), math.cos(r)),
            15: (-0.2 - 2 * math.sin(r), 2 * math.cos(r)), 16: (0.2 + 2 * math.sin(r), 2 * math.cos(r)),
            23: (-0.2, 1), 24: (0.2, 1),
        }
        lms, noisy = [], {}
        for lid, (x, y) in pts.items():
            nx, ny = x + rng.gauss(0, sigma), y + rng.gauss(0, sigma)
            noisy[lid] = (nx, ny)
            lms.append(Landmark(id=lid, x=nx, y=ny, z=0, visibility=vis))
        # observed left-arm angle from shoulder->elbow vs vertical
        dx, dy = noisy[13][0] - noisy[11][0], noisy[13][1] - noisy[11][1]
        obs = math.degrees(math.atan2(-dx, dy))
        trust.append(abs(obs - ang) <= ANGLE_TOL_DEG)
        issue = "OUT_OF_FRAME" if st == "out_of_frame" else None
        frames.append(PoseFrame(frame_index=i, t_ms=t, landmarks=lms, detected=True, capture_issue=issue))
        if st == "out_of_frame":
            trust[-1] = False
    return PoseSequence(source=SequenceSource.SYNTHETIC, coordinate_space="WORLD_M", frames=frames), trust


def truth_label(trust):
    """VALID if >= TRUE_RATIO of slots trustworthy and no trusted-gap longer than MAX_GAP_MS."""
    if len(trust) < 30 or sum(trust) / len(trust) < TRUE_RATIO:
        return False
    last, worst = -1, 0
    for i, ok in enumerate(trust):
        if ok:
            worst = max(worst, (i - last) * 1000 / FPS if last >= 0 else 0)
            last = i
    worst = max(worst, (len(trust) - 1 - last) * 1000 / FPS)
    return worst <= MAX_GAP_MS


def make_states(n, p_deg, p_miss, burst, rng):
    states = ["good"] * n
    if burst:  # a few contiguous bursts (occlusion / leaving frame)
        total = int(n * (p_deg + p_miss))
        while total > 0:
            length = min(total, rng.randint(3, 20))
            start = rng.randrange(0, max(1, n - length))
            kind = "degraded" if rng.random() < p_deg / max(p_deg + p_miss, 1e-9) else rng.choice(["missing", "out_of_frame"])
            for j in range(start, start + length):
                states[j] = kind
            total -= length
    else:
        for i in range(n):
            u = rng.random()
            states[i] = "missing" if u < p_miss else "degraded" if u < p_miss + p_deg else "good"
    return states


def corpus(seed=2026):
    rng = random.Random(seed)
    cases = []
    for k in range(600):
        reps = rng.choice([1, 2, 3])
        angles = true_angles(reps)
        p_deg, p_miss = rng.choice([0, .05, .1, .15, .2, .3, .45]), rng.choice([0, .02, .05, .1, .2, .35])
        states = make_states(len(angles), p_deg, p_miss, rng.random() < .5, rng)
        seq, trust = build(angles, states, rng)
        cases.append((seq, truth_label(trust), (p_deg, p_miss)))
    return cases


def evaluate(cases, **override):
    cfg = dataclasses.replace(default_quality_config(), **override)
    fa = fr = tp = tn = 0
    for seq, valid, _ in cases:
        ok = validate_sequence(seq, ExerciseId.FORWARD_ARM_RAISE, cfg).status is QualityStatus.ASSESSABLE
        if ok and not valid: fa += 1
        elif not ok and valid: fr += 1
        elif ok: tp += 1
        else: tn += 1
    return {"false_accept": fa, "false_reject": fr, "true_accept": tp, "true_reject": tn}


def main(out: Path):
    cases = corpus()
    n_valid = sum(v for _, v, _ in cases)
    n_invalid = len(cases) - n_valid
    base = {"false_accept": n_invalid, "false_reject": 0, "true_accept": n_valid, "true_reject": 0}
    default = evaluate(cases)
    grid = []
    for ratio in (0.6, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95):
        for vis in (0.3, 0.4, 0.5, 0.6, 0.7):
            r = evaluate(cases, usable_ratio_threshold=ratio, minimum_visibility=vis)
            r.update(ratio=ratio, visibility=vis)
            grid.append(r)
    # exact fixtures required by the protocol
    from app.perception import validate_sequence as vs
    rng = random.Random(1)
    fx = {}
    s, _ = build(true_angles(1), ["good"] * 61, rng); r = vs(s, ExerciseId.FORWARD_ARM_RAISE)
    fx["61/61"] = (r.usable_count, r.total_count, r.status.value, r.reason_codes)
    st = ["good"] * 45 + ["missing"] * 16
    s, _ = build(true_angles(1), st, rng); r = vs(s, ExerciseId.FORWARD_ARM_RAISE)
    fx["45/61"] = (r.usable_count, r.total_count, r.status.value, r.reason_codes)
    st = [("missing" if i % 5 == 4 else "good") for i in range(100)]
    s, _ = build([0.0] * 100, st, rng); r = vs(s, ExerciseId.FORWARD_ARM_RAISE)
    fx["80/100 exactly 80%"] = (r.usable_count, r.total_count, r.status.value, r.reason_codes)
    s, _ = build([], [], rng); r = vs(s, ExerciseId.FORWARD_ARM_RAISE)
    fx["empty"] = (r.usable_count, r.total_count, r.status.value, r.reason_codes)
    result = {"corpus": {"n": len(cases), "valid": n_valid, "invalid": n_invalid, "seed": 2026},
              "always_score": base, "gate_default": default, "grid": grid, "fixtures": fx,
              "config_version": default_quality_config().version}
    out.write_text(json.dumps(result, indent=2))
    print(json.dumps({k: result[k] for k in ("corpus", "always_score", "gate_default", "fixtures")}, indent=2))
    print("ratio vis  FA  FR")
    for g in grid:
        print(f'{g["ratio"]:.2f} {g["visibility"]:.1f} {g["false_accept"]:4d} {g["false_reject"]:4d}')


if __name__ == "__main__":
    main(Path(sys.argv[1]))
