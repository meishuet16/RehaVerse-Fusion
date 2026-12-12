"""P4-private temporal policy proposal; 250 ms is uncalibrated, not C0 approval."""

from collections.abc import Sequence

from app.replay.angle_inputs import AngleSample, finite_number

DEFAULT_MAX_OBSERVATION_GAP_MS = 250.0
OBSERVATION_POLICY_VERSION = "p4-internal-observation-gap-v1"


def require_gap_limit(max_gap_ms: float) -> None:
    if not finite_number(max_gap_ms) or max_gap_ms <= 0:
        raise ValueError("maximum observation gap must be positive and finite")


def observation_gap_before_ids(samples: Sequence[AngleSample], max_gap_ms: float) -> tuple[int, ...]:
    """Scan ORIGINAL received observations, before filtering or downsampling.

    Return the next observed original ID after missing data, an explicit break or
    a timestamp delta strictly greater than the bound. Never infer capture slots
    from sparse frame IDs. Leading/trailing missing IDs are separately excluded.
    """
    require_gap_limit(max_gap_ms)
    gaps = []
    pending = False
    for i, sample in enumerate(samples):
        if i and (not sample.continuous_from_previous or sample.t_ms - samples[i - 1].t_ms > max_gap_ms):
            pending = True
        if sample.angles_deg is None:
            pending = True
        else:
            if pending:
                gaps.append(sample.frame_id)
            pending = False
    return tuple(gaps)
