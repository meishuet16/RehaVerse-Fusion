"""Reproducible research screening and evaluation. No production use.

Tune on development/validation only, freeze the configuration, then evaluate.
Run from backend with --tune PATH or --evaluate CONFIG --output PATH.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import time
from dataclasses import asdict, replace
from pathlib import Path
from statistics import mean, median

from app.replay.angle_pause import measure_angle_holds
from app.replay.pause_candidate import candidate_pause
from app.replay.pause_gap_candidate import GapConfig, measure_gap_candidate
from app.replay.pause_research import ResearchConfig, detect, quality
from app.replay.pause_research_data import scenarios

METHODS = ("M1", "M2", "M3", "M4", "M5")


def baseline_samples(case):
    positions = {k: i for i, k in enumerate(case.expected_ids)}
    result, prior = [], -1
    for s in case.samples:
        p = positions[s.frame_id]
        result.append(replace(s, continuous_from_previous=False) if prior >= 0 and p != prior + 1 else s)
        prior = p
    return tuple(result)


def run_method(case, method, config):
    if not quality(case.samples, case.expected_ids):
        return "UNAVAILABLE", None, (), 0
    samples = baseline_samples(case)
    if method == "M1":
        r = measure_angle_holds(samples, case.excursions)
        return (
            ("PARTIAL" if r.status == "UNAVAILABLE" and r.intervals else r.status),
            r.duration_ms,
            tuple((h.start_ms, h.end_ms) for h in r.intervals),
            0,
        )
    if method == "M2":
        r = candidate_pause(samples, case.excursions)
        return r["status"], r["duration_ms"], tuple((h["start_ms"], h["end_ms"]) for h in r["intervals"]), 0
    if method == "M3":
        r = measure_gap_candidate(samples, case.expected_ids, case.excursions, GapConfig())
        return (
            r.status,
            r.duration_ms,
            tuple((h.interval.start_ms, h.interval.end_ms) for h in r.holds),
            len(r.estimates),
        )
    r = detect(samples, case.expected_ids, case.excursions, config, adaptive=method == "M5")
    return r.status, r.duration_ms, tuple((h.start_ms, h.end_ms) for h in r.intervals), r.estimated_count


def evaluate(cases, configs, methods=METHODS):
    rows = []
    for case in cases:
        gate = quality(case.samples, case.expected_ids)
        for method in methods:
            start = time.perf_counter_ns()
            status, duration, holds, estimated = run_method(
                case, method, configs.get(method, ResearchConfig())
            )
            elapsed = (time.perf_counter_ns() - start) / 1e6
            numeric = duration is not None and status in ("MEASURED", "ESTIMATED")
            truth = max((b - a for a, b in case.truth), default=0.0)
            target = max(case.truth, key=lambda h: h[1] - h[0], default=None)
            found = max(holds, key=lambda h: h[1] - h[0], default=None)
            localization = (
                (abs(found[0] - target[0]) + abs(found[1] - target[1])) / 2
                if numeric and found and target
                else None
            )
            rows.append(
                {
                    "id": case.id,
                    "split": case.split,
                    "category": case.category,
                    "exercise": case.exercise,
                    "severity": case.severity,
                    "method": method,
                    "gate": gate,
                    "intentional_reject": case.intended_reject,
                    "status": status,
                    "numeric": numeric,
                    "truth": truth,
                    "duration": duration if numeric else None,
                    "error": abs(duration - truth) if numeric else None,
                    "localization": localization,
                    "estimated_fraction": estimated / len(case.expected_ids),
                    "elapsed_ms": elapsed,
                }
            )
    return rows


def percentile(values, p):
    if not values:
        return None
    s = sorted(values)
    return s[max(0, math.ceil(p * len(s)) - 1)]


def summary(rows, *, bootstrap=False):
    n = len(rows)
    if not n:
        return {}
    nums = [r for r in rows if r["numeric"]]
    errors = [r["error"] for r in nums]
    loc = [r["localization"] for r in nums if r["localization"] is not None]
    pos = [r for r in rows if r["truth"] > 0]
    neg = [r for r in rows if r["truth"] == 0]
    gate = [r for r in rows if r["gate"]]
    false = sum(r["numeric"] and r["duration"] > 0 for r in neg)
    missed = sum(r["numeric"] and r["duration"] == 0 for r in pos)
    abstain_pos = sum(not r["numeric"] for r in pos)
    rejected = [r for r in rows if r["intentional_reject"]]
    rng = random.Random(8191)
    boot = [mean(rng.choices(errors, k=len(errors))) for _ in range(200)] if errors and bootstrap else []
    return {
        "cases": n,
        "gate_pass": len(gate),
        "numeric": len(nums),
        "numeric_coverage": len(nums) / n,
        "quality_gated_coverage": sum(r["numeric"] for r in gate) / len(gate) if gate else None,
        "measured": sum(r["status"] == "MEASURED" for r in rows),
        "estimated": sum(r["status"] == "ESTIMATED" for r in rows),
        "partial": sum(r["status"] == "PARTIAL" for r in rows),
        "unavailable": sum(r["status"] == "UNAVAILABLE" for r in rows),
        "positive": len(pos),
        "negative": len(neg),
        "false": false,
        "missed_numeric": missed,
        "false_rate": false / len(neg) if neg else None,
        "missed_rate": missed / len(pos) if pos else None,
        "positive_abstentions": abstain_pos,
        "end_to_end_miss_or_abstain_rate": (missed + abstain_pos) / len(pos) if pos else None,
        "mae_ms": mean(errors) if errors else None,
        "median_error_ms": median(errors) if errors else None,
        "p95_error_ms": percentile(errors, 0.95),
        "mae_bootstrap_95_ms": [percentile(boot, 0.025), percentile(boot, 0.975)] if boot else None,
        "localization_mae_ms": mean(loc) if loc else None,
        "estimated_sample_fraction": mean(r["estimated_fraction"] for r in rows),
        "intentional_rejections": len(rejected),
        "incorrect_quality_accepts": sum(r["gate"] for r in rejected),
        "mean_runtime_ms": mean(r["elapsed_ms"] for r in rows),
        "p95_runtime_ms": percentile([r["elapsed_ms"] for r in rows], 0.95),
    }


def score(rows):
    s = summary(rows)
    return (
        4 * (s["false_rate"] or 0)
        + 2 * (s["end_to_end_miss_or_abstain_rate"] or 0)
        + 1
        - s["numeric_coverage"]
        + (s["mae_ms"] or 0) / 1500
    )


def tune():
    base = ResearchConfig()
    # Structured one-factor screening covers each requested parameter value.
    configs = [base]
    for field, values in (
        ("gap_fraction", (0.03, 0.07, 0.10)),
        ("gap_ms", (100, 200, 250)),
        ("window_ms", (100, 200, 400)),
        ("slope_deg_s", (0.4, 1.5)),
        ("range_deg", (0.8, 2.5)),
    ):
        configs.extend(replace(base, **{field: v}) for v in values)
    dev = list(scenarios("development"))
    val = list(scenarios("validation"))
    screen = [c for c in dev if int(c.id) % 5 == 0]  # stratified 120-case screen
    chosen, logs = {}, {}
    for method in ("M4", "M5"):
        screened = [(score(evaluate(screen, {method: c}, (method,))), i) for i, c in enumerate(configs)]
        finalists = [configs[i] for _, i in sorted(screened)[:3]]
        dev_scores = [(score(evaluate(dev, {method: c}, (method,))), i) for i, c in enumerate(finalists)]
        candidates = [finalists[i] for _, i in sorted(dev_scores)[:2]]
        val_scores = [(score(evaluate(val, {method: c}, (method,))), i) for i, c in enumerate(candidates)]
        best = candidates[min(val_scores)[1]]
        chosen[method] = asdict(best)
        logs[method] = {
            "screen": [{"score": s, "config": asdict(configs[i])} for s, i in sorted(screened)],
            "development": [{"score": s, "config": asdict(finalists[i])} for s, i in sorted(dev_scores)],
            "validation": [{"score": s, "config": asdict(candidates[i])} for s, i in sorted(val_scores)],
        }
    return {
        "version": "p4-research-freeze-v1",
        "selection": "development screening, full development, validation",
        "configs": chosen,
        "selection_evidence": logs,
    }


def report(frozen):
    configs = {m: ResearchConfig(**v) for m, v in frozen["configs"].items()}
    rows = evaluate(scenarios(), configs)
    groups = {}
    for split in ("development", "validation", "locked"):
        split_rows = [r for r in rows if r["split"] == split]
        groups[split] = {}
        for method in METHODS:
            sub = [r for r in split_rows if r["method"] == method]
            common = {r["id"] for r in split_rows if r["numeric"] and r["method"] == method}
            for other in METHODS:
                common &= {r["id"] for r in split_rows if r["method"] == other and r["numeric"]}
            groups[split][method] = {
                "overall": summary(sub, bootstrap=True),
                "all_method_intersection": summary([r for r in sub if r["id"] in common]),
                "by_exercise": {
                    v: summary([r for r in sub if r["exercise"] == v])
                    for v in sorted({r["exercise"] for r in sub})
                },
                "by_category": {
                    v: summary([r for r in sub if r["category"] == v])
                    for v in sorted({r["category"] for r in sub})
                },
                "by_severity": {
                    v: summary([r for r in sub if r["severity"] == v])
                    for v in sorted({r["severity"] for r in sub})
                },
                "by_status": {
                    v: summary([r for r in sub if r["status"] == v])
                    for v in sorted({r["status"] for r in sub})
                },
            }
    return {
        "version": "p4-research-evaluation-v1",
        "scope": "synthetic only",
        "configs": frozen["configs"],
        "groups": groups,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--tune", type=Path)
    group.add_argument("--evaluate", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.tune:
        args.tune.write_text(json.dumps(tune(), indent=2, allow_nan=False) + "\n", encoding="utf-8")
    else:
        if not args.output:
            parser.error("--output is required with --evaluate")
        frozen = json.loads(args.evaluate.read_text(encoding="utf-8"))
        args.output.write_text(
            json.dumps(report(frozen), separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8"
        )
