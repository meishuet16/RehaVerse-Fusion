"""Synthetic generator m6-v1. Locked seeds are disjoint from historical seeds."""

import random

from app.replay.angle_inputs import AngleSample
from app.replay.pause_research_data import EXERCISES, Scenario, interpolate

CATEGORIES = (
    "normal",
    "hold400",
    "hold1500",
    "slow",
    "noise",
    "random",
    "consecutive",
    "hidden",
    "irregular",
    "leading",
    "trailing",
    "mixed",
    "reject",
)


def generate(index, seed_base=910000):
    seed = seed_base + index
    rng = random.Random(seed)
    category = CATEGORIES[index // 32]
    fps = (15, 20, 30, 40)[index % 4]
    side = index // 4 % 2
    excursion = (90.0, 75.0)[side]
    ramp = rng.uniform(1150, 2250)
    height = rng.uniform(0.34, 0.8) * excursion
    hold = (
        0
        if category in ("normal", "slow")
        else 400
        if category == "hold400"
        else 1500
        if category == "hold1500"
        else rng.uniform(380, 1600)
    )
    end = 2 * ramp + hold
    knots = [(0, 0), (ramp, height), (ramp + hold, height), (end, 0)]
    if category == "slow":
        end = rng.uniform(8100, 16500)
        knots = [(0, 0), (end, rng.uniform(19, 34))]
    truth = ((ramp, ramp + hold),) if hold else ()
    jitter = 0.24 if category in ("irregular", "mixed") else 0.015
    times = [0.0]
    while times[-1] < end:
        times.append(min(end, times[-1] + 1000 / fps * rng.uniform(1 - jitter, 1 + jitter)))
    n = len(times)
    c = min(range(n), key=lambda i: abs(times[i] - end / 2))
    missing = set()
    if category in ("random", "mixed"):
        missing = set(rng.sample(range(2, n - 2), int(n * rng.uniform(0.025, 0.12))))
    if category == "consecutive":
        length = max(1, round((100, 150, 200, 250)[index // 8 % 4] * fps / 1000) - 1)
        missing = set(range(c, c + length))
    if category == "hidden":
        missing = {c}
        # An excursion wholly inside the dropout splits the true hold.
        truth = tuple(
            (a, b) for a, b in ((ramp, times[c] - 12), (times[c] + 12, ramp + hold)) if b - a >= 300
        )
    if category in ("leading", "trailing"):
        missing = {0, 1} if category == "leading" else {n - 2, n - 1}
    if category == "reject":
        missing = set(range(n // 4))
    noise = rng.uniform(0.12, 0.62) if category in ("mixed", "noise") else 0
    scale = rng.uniform(0.86, 1)
    ids = tuple(7 + 5 * i for i in range(n))
    samples = tuple(
        AngleSample(
            ids[i],
            t,
            None
            if i in missing
            else tuple(5 + interpolate(knots, t) * s + rng.gauss(0, noise) for s in (1, scale)),
        )
        for i, t in enumerate(times)
        if category != "mixed" or i != c
    )
    return Scenario(
        str(seed),
        "fresh" if seed_base == 910000 else "test",
        category,
        EXERCISES[side],
        samples,
        ids,
        (excursion, excursion),
        truth,
        category == "reject",
    ), fps
