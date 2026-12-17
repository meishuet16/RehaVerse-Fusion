"""M6-v1. Select k on historical development and validation, then freeze."""

import json
import sys
import time
from pathlib import Path
from statistics import mean

from app.replay.pause_m6 import detect
from app.replay.pause_m6_data import generate
from app.replay.pause_research import ResearchConfig, quality
from app.replay.pause_research_benchmark import METHODS, evaluate, score, summary
from app.replay.pause_research_data import scenarios

E = Path("../docs/replay/evidence")
CONFIG = E / "M6_CONFIG.json"
variants = ("A", "B", "C")


def row(c, k, v):
    gate = quality(c.samples, c.expected_ids)
    start = time.perf_counter_ns()
    r = detect(c.samples, c.expected_ids, c.excursions, k=k, variant=v, gate=gate)
    elapsed = (time.perf_counter_ns() - start) / 1e6
    truth = max((b - a for a, b in c.truth), default=0.0)
    target = max(c.truth, key=lambda t: t[1] - t[0], default=None)
    found = max(r.inferred, key=lambda h: h.duration, default=None)
    numeric = r.duration_ms is not None
    loc = (
        (abs(found.start_ms - target[0]) + abs(found.end_ms - target[1])) / 2
        if numeric and found and target
        else None
    )
    return dict(
        id=c.id,
        method="M6-" + v,
        category=c.category,
        exercise=c.exercise,
        gate=gate,
        intentional_reject=c.intended_reject,
        status=r.status,
        numeric=numeric,
        truth=truth,
        duration=r.duration_ms,
        error=abs(r.duration_ms - truth) if numeric else None,
        localization=loc,
        estimated_fraction=len(r.estimated_ids) / len(c.expected_ids),
        elapsed_ms=elapsed,
        local=[(h.start_ms, h.end_ms) for h in r.observed],
    )


def tune():
    scores = {}
    for split in ("development", "validation"):
        cases = list(scenarios(split))
        scores[split] = {k: score([row(c, k, "C") for c in cases]) for k in (2, 3, 4)}
    finalists = sorted((2, 3, 4), key=scores["development"].get)[:2]
    k = min(finalists, key=scores["validation"].get)
    CONFIG.write_text(
        json.dumps(
            dict(
                version="m6-v1",
                generator="m6-v1",
                k=k,
                scores=scores,
                exposure_limit=0.2,
                min_support_ms=300,
                seed_base=910000,
                count=416,
            ),
            indent=2,
        )
        + "\n"
    )


def partial(rows, truths):
    intervals = hits = useful = 0
    errors = []
    overlaps = []
    for r in rows:
        if r["status"] != "PARTIAL":
            continue
        ok = []
        for a, b in r["local"]:
            truth = truths[r["id"]]
            intersection = sum(max(0, min(b, y) - max(a, x)) for x, y in truth)
            overlaps.append(intersection / (b - a))
            ok.append(overlaps[-1] >= 0.8)
        intervals += len(ok)
        hits += sum(ok)
        useful += bool(ok) and all(ok)
        if ok:
            errors.append(abs(max(b - a for a, b in r["local"]) - r["truth"]))
    return dict(
        intervals=intervals,
        unsupported=intervals - hits,
        precision=hits / intervals if intervals else None,
        mean_overlap=mean(overlaps) if overlaps else None,
        useful_cases=useful,
        longest_vs_full_mae_ms=mean(errors) if errors else None,
    )


def locked():
    cfg = json.loads(CONFIG.read_text())
    data = [generate(i) for i in range(cfg["count"])]
    cases = [c for c, _ in data]
    assert len({c.samples for c in cases}) == len(cases)
    fps = {c.id: f for c, f in data}
    truths = {c.id: c.truth for c in cases}
    original = [hash(c.samples) for c in cases]
    configs = {
        m: ResearchConfig(**v)
        for m, v in json.loads((E / "P4_RESEARCH_FROZEN_CONFIG.json").read_text())["configs"].items()
    }
    rows = evaluate(cases, configs)
    for c in cases:
        for v in variants:
            rows.append(row(c, cfg["k"], v))
    assert original == [hash(c.samples) for c in cases]
    from app.replay.pause_research import detect as historical
    from app.replay.pause_research_benchmark import baseline_samples

    for c, r in zip(cases, [r for r in rows if r["method"] == "M4"], strict=True):
        r["local"] = [
            (h.start_ms, h.end_ms)
            for h in historical(baseline_samples(c), c.expected_ids, c.excursions, configs["M4"]).intervals
            if not h.estimated
        ]
    methods = (*METHODS, "M6-A", "M6-B", "M6-C")
    common = set.intersection(
        *[{r["id"] for r in rows if r["method"] == m and r["numeric"]} for m in methods]
    )
    report = {}
    for m in methods:
        sub = [r for r in rows if r["method"] == m]
        report[m] = dict(
            overall=summary(sub, bootstrap=True), common=summary([r for r in sub if r["id"] in common])
        )
        if m in ("M4", "M6-A", "M6-B", "M6-C"):
            report[m]["partial"] = partial(sub, truths)
        for key in ("exercise", "category", "fps"):
            for r in sub:
                r["fps"] = fps[r["id"]]
            report[m][key] = {
                x: summary([r for r in sub if r[key] == x]) for x in sorted({r[key] for r in sub})
            }
    (E / "M6_LOCKED.json").write_text(json.dumps(report, separators=(",", ":"), allow_nan=False) + "\n")


if __name__ == "__main__":
    {"tune": tune, "locked": locked}[sys.argv[1]]()
