"""Bounded, deterministic DTW for internal fully observed angle experiments only."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from app.replay.angle_inputs import AngleSample, validate_samples
from app.replay.observation_policy import (
    DEFAULT_MAX_OBSERVATION_GAP_MS,
    OBSERVATION_POLICY_VERSION,
    observation_gap_before_ids,
    require_gap_limit,
)


@dataclass(frozen=True)
class DtwConfig:
    """Internal, bounded configuration. No clinical or shared wire authority."""

    max_selected_samples: int = 300
    max_source_samples: int = 10000
    missing_policy: str = "reject"
    config_version: str = "p4-internal-dtw-config-v2"
    max_observation_gap_ms: float = DEFAULT_MAX_OBSERVATION_GAP_MS
    observation_policy_version: str = OBSERVATION_POLICY_VERSION

    def __post_init__(self) -> None:
        if type(self.max_selected_samples) is not int or not 2 <= self.max_selected_samples <= 300:
            raise ValueError("selected sample cap must be an integer in [2, 300]")
        if type(self.max_source_samples) is not int or not 1 <= self.max_source_samples <= 10000:
            raise ValueError("source sample cap must be an integer in [1, 10000]")
        if self.missing_policy not in {"reject", "exclude"}:
            raise ValueError("missing policy must be reject or explicitly exclude")
        require_gap_limit(self.max_observation_gap_ms)
        if self.observation_policy_version != OBSERVATION_POLICY_VERSION:
            raise ValueError("unsupported observation policy version")
        if self.config_version != "p4-internal-dtw-config-v2":
            raise ValueError("unsupported internal DTW configuration version")


DEFAULT_DTW_CONFIG = DtwConfig()


@dataclass(frozen=True)
class AngleAlignment:
    # Original input frame IDs, never filtered-array positions or warped timestamps.
    frame_pairs: tuple[tuple[int, int], ...]
    raw_cost_deg: float
    mean_path_cost_deg: float
    algorithm_version: str = "p4-internal-angle-dtw-v1"
    config: DtwConfig = DtwConfig()
    excluded_reference_ids: tuple[int, ...] = ()
    excluded_attempt_ids: tuple[int, ...] = ()
    reference_gap_before_ids: tuple[int, ...] = ()
    attempt_gap_before_ids: tuple[int, ...] = ()
    endpoint_coverage: str = "COMPLETE"

    @property
    def coverage_status(self) -> str:
        """Describes observation coverage, never angular correctness."""
        return (
            "PARTIAL"
            if any(
                (
                    self.excluded_reference_ids,
                    self.excluded_attempt_ids,
                    self.reference_gap_before_ids,
                    self.attempt_gap_before_ids,
                    self.endpoint_coverage != "COMPLETE",
                )
            )
            else "FULLY_OBSERVED"
        )


def align_angles(
    reference: Sequence[AngleSample], attempt: Sequence[AngleSample], config: DtwConfig = DEFAULT_DTW_CONFIG
) -> AngleAlignment:
    """Mean absolute channel distance; diagonal, vertical, horizontal tie order.

    Deliberately no PoseSequence, mask adapter, resampling or shared AlignmentResult.
    Exact input points are not sampled here. At most 300 observed samples per side
    and 90,000 cells. Under explicit exclude policy only, gaps are retained in
    result metadata and not interpreted as observed continuous motion.
    """
    n, m = len(reference), len(attempt)
    if n > config.max_source_samples or m > config.max_source_samples:
        raise ValueError(f"internal source limit is {config.max_source_samples} samples")
    if n > config.max_selected_samples or m > config.max_selected_samples:
        raise ValueError(f"internal DTW limit is {config.max_selected_samples} samples per sequence")
    channels = validate_samples(reference)
    if validate_samples(attempt) != channels:
        raise ValueError("reference and attempt channel counts differ")
    ref_gaps = observation_gap_before_ids(reference, config.max_observation_gap_ms)
    att_gaps = observation_gap_before_ids(attempt, config.max_observation_gap_ms)
    if config.missing_policy == "reject" and (ref_gaps or att_gaps):
        raise ValueError("discontinuous input requires an approved missing-data policy")
    return _align_selected(reference, attempt, config, ref_gaps, att_gaps)


def _align_selected(reference, attempt, config, ref_gaps, att_gaps) -> AngleAlignment:
    """Numerical kernel. Caller checked full source coverage BEFORE selection.

    Selected timestamps must not be reinterpreted as original observation gaps.
    Only align_angles/align_tracks use this private bounded kernel.
    """
    n, m = len(reference), len(attempt)
    if n > config.max_selected_samples or m > config.max_selected_samples:
        raise ValueError("internal selected sample limit exceeded")
    channels = validate_samples(reference)
    if validate_samples(attempt) != channels:
        raise ValueError("reference and attempt channel counts differ")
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
    return AngleAlignment(
        tuple(pairs),
        costs[n][m],
        costs[n][m] / len(pairs),
        config=config,
        reference_gap_before_ids=ref_gaps,
        attempt_gap_before_ids=att_gaps,
    )
