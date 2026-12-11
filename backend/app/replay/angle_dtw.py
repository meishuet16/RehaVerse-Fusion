"""Bounded, deterministic DTW for internal fully observed angle experiments only."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from app.replay.angle_inputs import AngleSample, validate_samples


@dataclass(frozen=True)
class AngleAlignment:
    # Original input frame IDs, never filtered-array positions or warped timestamps.
    frame_pairs: tuple[tuple[int, int], ...]
    raw_cost_deg: float
    mean_path_cost_deg: float
    algorithm_version: str = "p4-internal-angle-dtw-v1"


def align_angles(reference: Sequence[AngleSample], attempt: Sequence[AngleSample]) -> AngleAlignment:
    """Mean absolute channel distance; diagonal, vertical, horizontal tie order.

    Deliberately no PoseSequence, mask adapter, resampling or shared AlignmentResult.
    Both input sequences are bounded to 300 observed samples, at most 90,000 cells.
    Missing samples or explicit discontinuities await approved integration semantics.
    """
    n, m = len(reference), len(attempt)
    if n > 300 or m > 300:
        raise ValueError("internal DTW limit is 300 samples per sequence")
    channels = validate_samples(reference)
    if validate_samples(attempt) != channels:
        raise ValueError("reference and attempt channel counts differ")
    if any(not s.continuous_from_previous for seq in (reference, attempt) for s in seq[1:]):
        raise ValueError("discontinuous input requires an approved missing-data policy")
    costs = [[math.inf] * (m + 1) for _ in range(n + 1)]
    parents: dict[tuple[int, int], tuple[int, int]] = {}
    costs[0][0] = 0.0
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            left, right = reference[i - 1].angles_deg, attempt[j - 1].angles_deg
            assert left is not None and right is not None  # validated above
            distance = sum(abs(a - b) for a, b in zip(left, right, strict=True)) / channels
            choices = ((i - 1, j - 1), (i - 1, j), (i, j - 1))
            parent = min(choices, key=lambda p: costs[p[0]][p[1]])
            costs[i][j] = distance + costs[parent[0]][parent[1]]
            parents[i, j] = parent
    i, j = n, m
    pairs = []
    while i and j:
        pairs.append((reference[i - 1].frame_id, attempt[j - 1].frame_id))
        i, j = parents[i, j]
    pairs.reverse()
    return AngleAlignment(tuple(pairs), costs[n][m], costs[n][m] / len(pairs))
