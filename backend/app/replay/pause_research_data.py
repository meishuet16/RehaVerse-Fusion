"""Deterministic synthetic trajectories with detector-independent ground truth.

Each category has 100 unique seeded trajectories, split 60/20/20. No real
recordings or participant data. Slot IDs are an explicit generator ledger.
"""

import random
from dataclasses import dataclass

from app.replay.angle_inputs import AngleSample

CATEGORIES = (
    "normal",
    "known_pause",
    "slow",
    "noise",
    "isolated_missing",
    "consecutive_missing",
    "hidden_motion",
    "irregular_time",
    "mixed",
    "quality_rejection",
)
EXERCISES = ("FORWARD_ARM_RAISE", "SHOULDER_ABDUCTION")


@dataclass(frozen=True)
class Scenario:
    id: str
    split: str
    category: str
    exercise: str
    samples: tuple[AngleSample, ...]
    expected_ids: tuple[int, ...]
    excursions: tuple[float, ...]
    truth: tuple[tuple[float, float], ...]
    intended_reject: bool

    @property
    def severity(self):
        fraction = (
            sum(s.angles_deg is None for s in self.samples) + len(self.expected_ids) - len(self.samples)
        )
        ratio = fraction / len(self.expected_ids)
        return (
            "none" if ratio == 0 else "under_5" if ratio < 0.05 else "5_to_20" if ratio <= 0.20 else "over_20"
        )


def interpolate(knots, t):
    for (ta, a), (tb, b) in zip(knots, knots[1:], strict=False):
        if t <= tb:
            return a + (b - a) * (t - ta) / (tb - ta)
    return knots[-1][1]


def generate(category_index, index):
    seed = 740000 + category_index * 1000 + index
    rng = random.Random(seed)
    category = CATEGORIES[category_index]
    exercise = EXERCISES[index % 2]
    excursion = 90.0 if index % 2 == 0 else 75.0
    split = "development" if index < 60 else "validation" if index < 80 else "locked"
    ramp = rng.uniform(800, 2400)
    hold = rng.choice((400.0, 1500.0, rng.uniform(500, 1300)))
    location = rng.uniform(0.32, 0.68)
    amplitude = rng.uniform(0.85, 1.0)
    if category == "normal":
        hold = 0
    knots = [(0.0, 0.0), (ramp, location), (ramp + hold, location), (2 * ramp + hold, 0.0)]
    truth = [(ramp, ramp + hold)] if hold >= 300 else []
    if category == "mixed" and index % 2 == 0:
        extra = rng.uniform(350, 700)
        knots = [
            (0.0, 0.0),
            (ramp / 2, location / 2),
            (ramp / 2 + extra, location / 2),
            (ramp + extra, location),
            (ramp + extra + hold, location),
            (2 * ramp + extra + hold, 0.0),
        ]
        truth = [(ramp / 2, ramp / 2 + extra), (ramp + extra, ramp + extra + hold)]
    if category == "slow":
        end = rng.uniform(8000, 18000)
        slope = rng.uniform(1.5, 4.0)
        location = min(0.85, slope * end / 1000 / excursion)
        knots = [(0.0, 0.0), (end, location)]
        truth = []
    end = knots[-1][0]
    fps = rng.choice((15, 24, 30, 40))
    jitter = 0.22 if category in ("irregular_time", "mixed") else 0.02
    times = [0.0]
    while times[-1] < end:
        times.append(min(end, times[-1] + 1000 / fps * (1 + rng.uniform(-jitter, jitter))))
    noise = rng.uniform(0.1, 0.65) if category in ("noise", "mixed") else 0
    missing = set()
    absent = set()
    n = len(times)
    center = (
        min(range(n), key=lambda i: abs(times[i] - (truth[-1][0] + truth[-1][1]) / 2)) if truth else n // 2
    )
    if category == "isolated_missing":
        missing = set(rng.sample(range(2, n - 2), min(n - 4, max(1, int(n * rng.uniform(0.01, 0.14))))))
    if category == "consecutive_missing":
        length = max(1, int(n * rng.uniform(0.01, 0.09)))
        missing = set(range(center, min(n, center + length)))
    if category == "mixed":
        missing = set(rng.sample(range(2, n - 2), max(1, int(n * 0.06))))
        absent = {max(1, center - 3)}
        missing |= absent
    if category == "quality_rejection":
        missing = set(range(int(n * 0.2), int(n * 0.48)))
    hidden = None
    if category == "hidden_motion" and truth:
        a, b = truth[-1]
        mid = (a + b) / 2
        half = rng.uniform(15, 38)
        hidden = (mid - half, mid + half, rng.uniform(8, 20))
        missing = {i for i, t in enumerate(times) if hidden[0] <= t <= hidden[1]}
        if not missing:
            missing = {center}
            hidden = (times[center] - half, times[center] + half, hidden[2])
        truth = truth[:-1] + [(a, hidden[0]), (hidden[1], b)]
    ids = tuple(100 + 3 * i for i in range(n))
    samples = []
    side_scale = rng.uniform(0.86, 1.0)
    for i, t in enumerate(times):
        if i in absent:
            continue
        phase = interpolate(knots, t)
        if hidden and hidden[0] < t < hidden[1]:
            phase += hidden[2] / excursion * (1 - abs(2 * (t - hidden[0]) / (hidden[1] - hidden[0]) - 1))
        angles = tuple(
            max(0, min(180, 5 + phase * excursion * amplitude * side + rng.gauss(0, noise)))
            for side in (1.0, side_scale)
        )
        samples.append(AngleSample(ids[i], t, None if i in missing else angles))
    truth = tuple((a, b) for a, b in truth if b - a >= 300)
    return Scenario(
        str(seed),
        split,
        category,
        exercise,
        tuple(samples),
        ids,
        (excursion, excursion),
        truth,
        category == "quality_rejection",
    )


def scenarios(split=None):
    for category in range(len(CATEGORIES)):
        for index in range(100):
            bucket = "development" if index < 60 else "validation" if index < 80 else "locked"
            if split is None or bucket == split:
                yield generate(category, index)
