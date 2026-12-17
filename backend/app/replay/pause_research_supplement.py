"""Supplemental fixed-config comparisons. Never selects or changes a candidate."""

import argparse
import json
from itertools import combinations
from pathlib import Path
from statistics import mean

from app.replay.pause_research import ResearchConfig
from app.replay.pause_research_benchmark import METHODS, evaluate, percentile, summary
from app.replay.pause_research_data import scenarios


def pairwise(rows):
    results = {}
    numeric = {
        method: {r["id"] for r in rows if r["method"] == method and r["numeric"]} for method in METHODS
    }
    for left, right in combinations(METHODS, 2):
        common = numeric[left] & numeric[right]
        results[left + "_" + right] = {
            method: summary([r for r in rows if r["method"] == method and r["id"] in common], bootstrap=True)
            for method in (left, right)
        }
    return results


def reconstruction_disagreement(cases):
    """Development-only comparison of left-hold and linear estimates.

    Only short, bracketed invalid received samples with stable neighbouring
    slopes are included. No estimate is treated as ground truth.
    """
    differences = []
    gap_count = 0
    for case in cases:
        by_id = {s.frame_id: s for s in case.samples}
        slots = [by_id.get(i) for i in case.expected_ids]
        valid = [s is not None and s.angles_deg is not None for s in slots]
        i = 0
        while i < len(slots):
            if valid[i]:
                i += 1
                continue
            start = i
            while i < len(slots) and not valid[i]:
                i += 1
            end = i
            if start < 2 or end + 1 >= len(slots) or (end - start) / len(slots) >= 0.05:
                continue
            if any(s is None for s in slots[start:end]) or not all(
                valid[j] for j in (start - 2, start - 1, end, end + 1)
            ):
                continue
            pre, left, right, post = (slots[j] for j in (start - 2, start - 1, end, end + 1))
            dt = right.t_ms - left.t_ms
            if max(dt, left.t_ms - pre.t_ms, post.t_ms - right.t_ms) > 150 or dt > 150:
                continue
            channels = list(
                zip(pre.angles_deg, left.angles_deg, right.angles_deg, post.angles_deg, strict=True)
            )
            stable = all(
                abs(b - a) <= 0.5
                and max(
                    abs((a - p) * 1000 / (left.t_ms - pre.t_ms)),
                    abs((q - b) * 1000 / (post.t_ms - right.t_ms)),
                    abs((b - a) * 1000 / dt),
                )
                <= 2
                for p, a, b, q in channels
            )
            if not stable:
                continue
            gap_count += 1
            for slot in slots[start:end]:
                fraction = (slot.t_ms - left.t_ms) / dt
                differences.extend(abs((b - a) * fraction) for _, a, b, _ in channels)
    return {
        "eligible_development_gaps": gap_count,
        "channel_sample_comparisons": len(differences),
        "mean_absolute_difference_deg": mean(differences) if differences else None,
        "p95_absolute_difference_deg": percentile(differences, 0.95),
        "interpretation": "Agreement is not evidence that hidden movement did not occur.",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    configs = {m: ResearchConfig(**v) for m, v in config["configs"].items()}
    rows = evaluate(scenarios("locked"), configs)
    result = {
        "version": "p4-research-supplement-v1",
        "scope": "locked pairwise comparisons; development-only reconstruction diagnostic",
        "pairwise": pairwise(rows),
        "reconstruction_diagnostic": reconstruction_disagreement(scenarios("development")),
    }
    args.output.write_text(
        json.dumps(result, separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
