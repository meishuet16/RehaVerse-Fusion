"""Deterministic synthetic gap experiments. No camera or participant data.

Run from backend with python -m app.replay.pause_gap_experiment --output PATH.
Ground truth describes the generated continuous trajectory, not detector output.
"""

import argparse
import json
import random
from dataclasses import replace
from pathlib import Path
from statistics import mean

from app.replay.angle_inputs import AngleSample
from app.replay.angle_pause import measure_angle_holds
from app.replay.pause_candidate import candidate_pause
from app.replay.pause_gap_candidate import GapConfig, measure_gap_candidate


def cases():
    for exercise, excursion in (("FORWARD_ARM_RAISE", 90), ("SHOULDER_ABDUCTION", 75)):
        for group, seed in (("development", 41), ("evaluation", 913)):
            for scenario, hold, period, noise in (
                ("complete", 1500, 25, 0),
                ("single_in_hold", 1500, 25, 0),
                ("single_in_motion", 400, 25, 0),
                ("isolated", 1500, 25, 0.1),
                ("coverage_near_80", 1500, 25, 0),
                ("coverage_below_80", 1500, 25, 0),
                ("threshold_gap", 1500, 40, 0),
                ("run_near_5", 1500, 25, 0),
                ("short_gap", 400, 25, 0),
                ("long_gap", 1500, 25, 0),
                ("changing", 400, 40, 0),
                ("hidden_motion", 400, 25, 0),
                ("slow", 0, 40, 0),
                ("noise_irregular", 1500, 40, 0.2),
                ("leading_trailing", 400, 40, 0),
            ):
                rng = random.Random(seed)
                times = [0.0]
                end = excursion / 0.003 if scenario == "slow" else 2000 + hold
                while times[-1] < end:
                    delta = period + (rng.uniform(-5, 5) if scenario == "noise_irregular" else 0)
                    times.append(min(end, times[-1] + delta))
                samples = []
                for i, t in enumerate(times):
                    if scenario == "slow":
                        angle = excursion * t / end
                    elif t < 1000:
                        angle = excursion * 0.5 * t / 1000
                    elif t <= 1000 + hold:
                        angle = excursion * 0.5
                    else:
                        angle = excursion * 0.5 * (end - t) / 1000
                    # A short hidden excursion breaks the 400 ms hold into
                    # two sub-threshold holds. The missing point hides its peak.
                    if scenario == "hidden_motion" and abs(t - 1200) < 25:
                        angle += 12 * (1 - abs(t - 1200) / 25)
                    noisy = max(0, min(180, angle + rng.gauss(0, noise)))
                    samples.append(AngleSample(i * 3, t, (noisy, noisy)))
                middle = min(range(len(times)), key=lambda i: abs(times[i] - (1000 + hold / 2)))
                missing = set()
                if scenario == "single_in_hold":
                    missing = {middle}
                elif scenario in ("single_in_motion", "changing"):
                    missing = {10}
                elif scenario == "isolated":
                    missing = set(range(10, len(samples) - 5, 11))
                elif scenario == "coverage_near_80":
                    missing = set(range(5, len(samples) - 5, 5))
                elif scenario == "coverage_below_80":
                    missing = set(range(5, len(samples) - 5, 4))
                elif scenario == "threshold_gap":
                    missing = set(range(middle, middle + 3))
                elif scenario == "run_near_5":
                    size = max(1, int(len(samples) * 0.05))
                    missing = set(range(middle, middle + size))
                elif scenario in ("short_gap", "long_gap"):
                    missing = set(range(middle, middle + (2 if scenario == "short_gap" else 9)))
                elif scenario == "hidden_motion":
                    missing = {min(range(len(times)), key=lambda i: abs(times[i] - 1200))}
                elif scenario == "leading_trailing":
                    missing = {0, len(samples) - 1}
                samples = tuple(
                    replace(s, angles_deg=None) if i in missing else s for i, s in enumerate(samples)
                )
                truth = 0 if scenario in ("hidden_motion", "slow") else hold
                interval = None if truth == 0 else (1000, 1000 + hold)
                yield group, seed, exercise, scenario, samples, (excursion, excursion), truth, interval


def run():
    rows = []
    for group, seed, exercise, scenario, samples, excursions, truth, interval in cases():
        ids = tuple(s.frame_id for s in samples)
        strict = measure_angle_holds(samples, excursions)
        window = (
            candidate_pause(samples, excursions)
            if strict.status == "MEASURED"
            else {"status": "UNAVAILABLE", "duration_ms": None, "intervals": []}
        )
        results = [
            (
                "strict",
                strict.status,
                strict.duration_ms,
                0,
                [(h.start_ms, h.end_ms) for h in strict.intervals],
            ),
            (
                "window",
                window["status"],
                window["duration_ms"],
                0,
                [(h["start_ms"], h["end_ms"]) for h in window["intervals"]],
            ),
        ]
        for threshold in (100, 150, 200):
            gap = measure_gap_candidate(samples, ids, excursions, GapConfig(max_gap_ms=threshold))
            results.append(
                (
                    f"gap_{threshold}",
                    gap.status,
                    gap.duration_ms,
                    len(gap.estimates),
                    [(h.interval.start_ms, h.interval.end_ms) for h in gap.holds],
                )
            )
        for algorithm, status, duration, estimated, holds in results:
            longest = max(holds, key=lambda h: h[1] - h[0], default=None)
            localization = None
            if interval and longest and duration is not None:
                localization = (abs(longest[0] - interval[0]) + abs(longest[1] - interval[1])) / 2
            rows.append(
                {
                    "split": group,
                    "seed": seed,
                    "exercise": exercise,
                    "scenario": scenario,
                    "algorithm": algorithm,
                    "expected_ms": truth,
                    "status": status,
                    "duration_ms": duration,
                    "absolute_error_ms": abs(duration - truth) if duration is not None else None,
                    "false_pause": duration is not None and truth == 0 and duration > 0,
                    "missed_pause": duration is not None and truth > 0 and duration == 0,
                    "observed_fraction": sum(s.angles_deg is not None for s in samples) / len(samples),
                    "estimated_fraction": estimated / len(samples),
                    "localization_error_ms": localization,
                }
            )
    summary = {}
    for algorithm in ("strict", "window", "gap_100", "gap_150", "gap_200"):
        selected = [r for r in rows if r["split"] == "evaluation" and r["algorithm"] == algorithm]
        errors = [r["absolute_error_ms"] for r in selected if r["absolute_error_ms"] is not None]
        locations = [r["localization_error_ms"] for r in selected if r["localization_error_ms"] is not None]
        summary[algorithm] = {
            "cases": len(selected),
            "measurable_or_estimated": len(errors),
            "duration_mae_ms": mean(errors) if errors else None,
            "false_pauses": sum(r["false_pause"] for r in selected),
            "missed_pauses": sum(r["missed_pause"] for r in selected),
            "measurement_coverage": len(errors) / len(selected),
            "mean_estimated_sample_fraction": mean(r["estimated_fraction"] for r in selected),
            "unavailable_or_partial_rate": 1 - len(errors) / len(selected),
            "localization_mae_ms": mean(locations) if locations else None,
        }
    return {
        "version": "p4-gap-experiment-v1",
        "scope": "synthetic only; no clinical validation",
        "evaluation_summary": summary,
        "cases": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = json.dumps(run(), indent=2, allow_nan=False) + "\n"
    if args.output:
        args.output.write_text(result, encoding="utf-8")
    else:
        print(result, end="")
