"""Frozen development/debug and held-out synthetic comparison; no default selection."""

import json
import platform
import random
import time
from dataclasses import asdict, replace
from pathlib import Path

from app.replay.angle_dtw import align_angles
from app.replay.angle_inputs import AngleSample
from app.replay.angle_pause import DEFAULT_PAUSE_CONFIG, measure_angle_holds
from app.replay.pause_candidate import WindowConfig, candidate_pause


def run():
    root = Path(__file__).resolve().parents[3]

    def fixture(name):
        d = json.loads((root / "fixtures/synthetic" / name).read_text())
        return tuple(
            AngleSample(i, t, (a,)) for i, (t, a) in enumerate(zip(d["t_ms"], d["angles_deg"], strict=True))
        )

    ref = fixture("angle_reference_61.json")
    paused = fixture("angle_paused_106.json")
    cases = [
        ("debug-inspected", "appendix", paused, 1500, 41, 0),
        ("development", "no_pause", ref, 0, 5, 0),
        ("development", "slow", tuple(AngleSample(i, i * 200, (i * 0.3,)) for i in range(61)), 0, 5, 0),
    ]
    debug_rng = random.Random(41)
    noisy_debug = tuple(
        replace(s, angles_deg=(max(0, min(180, s.angles_deg[0] + debug_rng.gauss(0, 0.2))),)) for s in paused
    )
    cases.append(("debug-inspected", "historical_noise", noisy_debug, 1500, 41, 0.2))
    for group, seeds in [("development", [5, 41]), ("held-out-synthetic", [913, 914, 915])]:
        for seed in seeds:
            for noise in [0, 0.1, 0.2, 0.4]:
                dt = 25 if seed % 2 else 50
                angles = list(range(0, 91, 2)) + list(range(88, -1, -2))
                values = angles[:23] + [44] * int(1200 / dt) + angles[23:]
                rng = random.Random(seed)
                samples = tuple(
                    AngleSample(i * 3, i * dt, (max(0, min(180, a + rng.gauss(0, noise))),))
                    for i, a in enumerate(values)
                )
                cases.append((group, "hold", samples, 1200, seed, noise))
    # Independent expectations: rest is excluded, two inserted blocks longest600ms.
    angles = [s.angles_deg[0] for s in ref]
    multiple = angles[:16] + [45] * 12 + angles[16:46] + [45] * 18 + angles[46:]
    cases += [
        (
            "held-out-synthetic",
            "multiple",
            tuple(AngleSample(i, i * 1000 / 30, (a,)) for i, a in enumerate(multiple)),
            600,
            916,
            0,
        ),
        (
            "held-out-synthetic",
            "rest",
            tuple(AngleSample(i, i * 40, (a,)) for i, a in enumerate([0] * 10 + angles + [0] * 10)),
            0,
            916,
            0,
        ),
        (
            "held-out-synthetic",
            "insufficient",
            tuple(AngleSample(i, i * 40, (0,)) for i in range(40)),
            None,
            916,
            0,
        ),
        (
            "held-out-synthetic",
            "missing",
            tuple(replace(s, angles_deg=None) if i == 30 else s for i, s in enumerate(paused)),
            None,
            916,
            0,
        ),
        (
            "held-out-synthetic",
            "resource",
            tuple(AngleSample(i, i * 30, (45,)) for i in range(5001)),
            None,
            916,
            0,
        ),
        (
            "held-out-synthetic",
            "slow",
            tuple(AngleSample(i, i * 100, (i * 0.15,)) for i in range(100)),
            0,
            916,
            0,
        ),
    ]
    short_hold = angles[:16] + [45] * 12 + angles[16:]
    cases.append(
        (
            "posthoc-diagnostic",
            "short_hold_window_limit",
            tuple(AngleSample(i, i * 1000 / 30, (a,)) for i, a in enumerate(short_hold)),
            400,
            917,
            0,
        )
    )
    rows = []
    for group, name, samples, expected, seed, noise in cases:
        row = {
            "group": group,
            "scenario": name,
            "seed": seed,
            "noise_sd_deg": noise,
            "expected_ms": expected,
            "samples": [asdict(s) for s in samples],
        }
        for algorithm in ["baseline", "candidate"]:
            start = time.perf_counter_ns()
            raw = (
                measure_angle_holds(samples, (81,))
                if algorithm == "baseline"
                else candidate_pause(samples, (81,))
            )
            result = (
                {"status": raw.status, "duration_ms": raw.duration_ms} if algorithm == "baseline" else raw
            )
            duration = result["duration_ms"]
            result.update(
                elapsed_ms=(time.perf_counter_ns() - start) / 1e6,
                absolute_error_ms=abs(duration - expected)
                if duration is not None and expected is not None
                else None,
                false_pause=expected == 0 and duration is not None and duration > 0,
                missed_pause=expected is not None and expected > 0 and duration == 0,
            )
            row[algorithm] = result
        rows.append(row)
    summary = {}
    for group in ["development", "debug-inspected", "held-out-synthetic", "posthoc-diagnostic"]:
        summary[group] = {}
        selected = [r for r in rows if r["group"] == group]
        for algorithm in ["baseline", "candidate"]:
            values = [r[algorithm] for r in selected]
            errors = [v["absolute_error_ms"] for v in values if v["absolute_error_ms"] is not None]
            summary[group][algorithm] = {
                "cases": len(values),
                "measured": sum(v["status"] == "MEASURED" for v in values),
                "unavailable": sum(v["status"] != "MEASURED" for v in values),
                "coverage": sum(v["status"] == "MEASURED" for v in values) / len(values),
                "false_pauses": sum(v["false_pause"] for v in values),
                "missed_pauses": sum(v["missed_pause"] for v in values),
                "mean_abs_error_ms": sum(errors) / len(errors) if errors else None,
            }
    return {
        "provenance": "SYNTHETIC_ONLY_NOT_CLINICAL",
        "environment": platform.platform(),
        "python": platform.python_version(),
        "baseline_config": asdict(DEFAULT_PAUSE_CONFIG),
        "candidate_config": asdict(WindowConfig()),
        "appendix": {
            "reference_samples": len(ref),
            "paused_samples": len(paused),
            "dtw_raw": align_angles(ref, paused).raw_cost_deg,
            "reference_candidate": candidate_pause(ref, (81,)),
            "paused_candidate": candidate_pause(paused, (81,)),
        },
        "summary": summary,
        "rows": rows,
        "selection": (
            "Default unchanged; held-out synthetic cases generated after candidate config freeze; "
            "inspected41/debug cases are not unseen evidence."
        ),
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
