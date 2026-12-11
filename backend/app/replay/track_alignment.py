"""Timestamp-selected bounded alignment, using P4-private angle metadata only."""

from bisect import bisect_left

from app.replay.angle_dtw import AngleAlignment, align_angles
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
    if len(track.samples) <= limit:
        return track.samples
    times = [s.t_ms for s in track.samples]
    positions = {0, len(times) - 1}
    for k in range(1, limit - 1):
        target = times[0] + (times[-1] - times[0]) * k / (limit - 1)
        right = bisect_left(times, target)
        candidates = (max(0, right - 1), min(len(times) - 1, right))
        positions.add(min(candidates, key=lambda i: (abs(times[i] - target), i)))
    # Repeated nearest selections are deduplicated; no synthetic interpolation.
    return tuple(track.samples[i] for i in sorted(positions))


def align_tracks(reference: AngleTrack, attempt: AngleTrack) -> AngleAlignment:
    require_compatible(reference, attempt)
    return align_angles(select_by_time(reference), select_by_time(attempt))
