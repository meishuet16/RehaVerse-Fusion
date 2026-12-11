"""Timestamp-selected bounded alignment, using P4-private angle metadata only."""

from bisect import bisect_left
from dataclasses import replace

from app.replay.angle_dtw import DEFAULT_DTW_CONFIG, AngleAlignment, DtwConfig, align_angles
from app.replay.angle_inputs import AngleSample
from app.replay.angle_track import AngleTrack, require_compatible


def select_by_time(track: AngleTrack, limit: int = 300) -> tuple[AngleSample, ...]:
    if type(limit) is not int or not 2 <= limit <= 300:
        raise ValueError("selection limit must be an integer between 2 and 300")
    if len(track.samples) > 10000:
        raise ValueError("internal source limit is 10000 samples")
    if any(s.angles_deg is None for s in track.samples) or any(
        not s.continuous_from_previous for s in track.samples[1:]
    ):
        raise ValueError("missing-data adapter policy is not approved")
    return _select_observed(track.samples, limit)


def _select_observed(samples: tuple[AngleSample, ...], limit: int) -> tuple[AngleSample, ...]:
    if len(samples) <= limit:
        return samples
    times = [s.t_ms for s in samples]
    positions = {0, len(times) - 1}
    for k in range(1, limit - 1):
        target = times[0] + (times[-1] - times[0]) * k / (limit - 1)
        right = bisect_left(times, target)
        candidates = (max(0, right - 1), min(len(times) - 1, right))
        positions.add(min(candidates, key=lambda i: (abs(times[i] - target), i)))
    # Repeated nearest selections are deduplicated; no synthetic interpolation.
    return tuple(samples[i] for i in sorted(positions))


def align_tracks(
    reference: AngleTrack, attempt: AngleTrack, config: DtwConfig = DEFAULT_DTW_CONFIG
) -> AngleAlignment:
    require_compatible(reference, attempt)
    for track in (reference, attempt):
        if len(track.samples) > config.max_source_samples:
            raise ValueError(f"internal source limit is {config.max_source_samples} samples")

    def prepare(track: AngleTrack):
        if config.missing_policy == "reject":
            selected = select_by_time(track, config.max_selected_samples)
            if len(selected) < 2:
                raise ValueError("insufficient usable samples: track alignment requires at least two")
            return selected, (), ()
        observed = []
        excluded = []
        gap_ids = []
        gap_pending = False
        for sample in track.samples:
            if sample.angles_deg is None:
                excluded.append(sample.frame_id)
                gap_pending = True
            else:
                if gap_pending or not sample.continuous_from_previous:
                    gap_ids.append(sample.frame_id)
                observed.append(sample)
                gap_pending = False
        if len(observed) < 2:
            raise ValueError("insufficient usable samples: track alignment requires at least two")
        return _select_observed(tuple(observed), config.max_selected_samples), tuple(excluded), tuple(gap_ids)

    ref, excluded_ref, gaps_ref = prepare(reference)
    att, excluded_att, gaps_att = prepare(attempt)
    result = align_angles(ref, att, config)
    return replace(
        result,
        excluded_reference_ids=excluded_ref,
        excluded_attempt_ids=excluded_att,
        reference_gap_before_ids=gaps_ref,
        attempt_gap_before_ids=gaps_att,
    )
