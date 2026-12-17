"""Deterministic synthetic stress evaluation, no threshold tuning or clinical claims."""

import json
import platform
import random
import time
import tracemalloc
from dataclasses import replace
from pathlib import Path

from app.replay.angle_dtw import DtwConfig
from app.replay.angle_inputs import AngleSample
from app.replay.angle_pause import measure_angle_holds
from app.replay.angle_track import AngleTrack
from app.replay.track_alignment import align_tracks


def run():
    root = Path(__file__).resolve().parents[3]

    def load(name):
        data = json.loads((root / "fixtures/synthetic" / name).read_text())
        return tuple(
            AngleSample(i, t, (a,))
            for i, (t, a) in enumerate(zip(data["t_ms"], data["angles_deg"], strict=True))
        )

    reference = load("angle_reference_61.json")
    paused = load("angle_paused_106.json")
    rng = random.Random(41)
    cases = [
        ("identical", reference, 0),
        ("invalid_reference", reference, None),
        ("faster_same_shape", tuple(replace(s, t_ms=s.t_ms / 2) for s in reference), 0),
        ("slower_same_shape", tuple(replace(s, t_ms=s.t_ms * 2) for s in reference), 0),
        ("known_hold", paused, 1500),
        ("irregular", tuple(replace(s, t_ms=s.t_ms + (i % 3) * 2) for i, s in enumerate(reference)), 0),
        (
            "noise_seed41",
            tuple(
                replace(s, angles_deg=(max(0, min(180, s.angles_deg[0] + rng.gauss(0, 0.2))),))
                for s in paused
            ),
            1500,
        ),
        ("missing", tuple(replace(s, angles_deg=None) if i == 30 else s for i, s in enumerate(paused)), None),
        ("slow_continuous_negative", tuple(AngleSample(i, i * 200, (i * 0.3,)) for i in range(61)), 0),
        ("resource_limit", tuple(AngleSample(i, i * 30, (45.0,)) for i in range(10001)), None),
    ]
    values = [s.angles_deg[0] for s in reference]
    rests = [0.0] * 15 + values + [0.0] * 15
    holds = values[:16] + [45.0] * 12 + values[16:46] + [45.0] * 18 + values[46:]
    cases += [
        ("initial_final_rest", tuple(AngleSample(i, i * 1000 / 30, (a,)) for i, a in enumerate(rests)), 0),
        (
            "multiple_annotated_holds",
            tuple(AngleSample(i, i * 1000 / 30, (a,)) for i, a in enumerate(holds)),
            600,
        ),
    ]
    result = []
    for name, attempt, expected in cases:
        tracemalloc.start()
        start = time.perf_counter_ns()
        row = {
            "scenario": name,
            "samples": len(attempt),
            "expected_longest_ms": expected,
            "provenance": "SYNTHETIC_STRESS_HELD_OUT_FROM_TUNING",
        }
        try:
            pause = measure_angle_holds(attempt, (0.0,) if name == "invalid_reference" else (81.0,))
            row.update(
                pause_status=pause.status,
                pause_ms=pause.duration_ms,
                pause_absolute_error_ms=abs(pause.duration_ms - expected)
                if pause.duration_ms is not None and expected is not None
                else None,
                false_pause=bool(expected == 0 and pause.duration_ms is not None and pause.duration_ms > 0),
            )

            def track(samples):
                return AngleTrack(tuple(samples), ("LEFT",), "FORWARD_ARM_RAISE", "synthetic", "synthetic")

            alignment = align_tracks(track(reference), track(attempt), DtwConfig())
            # Exact same-elapsed-time observations only, no interpolation or nearest fill.
            lookup = {round(s.t_ms, 6): s for s in reference}
            pairs = [
                (lookup[round(s.t_ms, 6)], s)
                for s in attempt
                if round(s.t_ms, 6) in lookup and s.angles_deg is not None
            ]
            direct = (
                sum(abs(a.angles_deg[0] - b.angles_deg[0]) for a, b in pairs) / len(pairs) if pairs else None
            )
            row.update(
                raw_cost=alignment.raw_cost_deg,
                mean_path_cost=alignment.mean_path_cost_deg,
                path_length=len(alignment.frame_pairs),
                coverage=alignment.coverage_status,
                direct_exact_time_mean_deg=direct,
                direct_matched_samples=len(pairs),
                path_original_endpoints=[alignment.frame_pairs[0], alignment.frame_pairs[-1]],
            )
        except ValueError as error:
            row["unavailable_reason"] = str(error)
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        row.update(elapsed_ms=(time.perf_counter_ns() - start) / 1e6, python_peak_bytes=peak)
        result.append(row)
    return {
        "seed": 41,
        "environment": platform.platform(),
        "processor": platform.processor(),
        "python": platform.python_version(),
        "config": "existing P4 defaults, no tuning; 250ms provisional observation gap",
        "cases": result,
        "limitations": (
            "Synthetic stress only. Exact-time baseline has differing support; report matched counts. "
            "Not accuracy superiority. Python tracing excludes native memory and adds timing overhead."
        ),
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
