"""P4-private track/reference wrapper, not an approved P1/P3 service adapter."""

from dataclasses import dataclass

from app.replay.angle_inputs import ReplayInputError, mask_received_samples
from app.replay.angle_pause import DEFAULT_PAUSE_CONFIG, AnglePause, PauseConfig, measure_angle_holds
from app.replay.angle_track import AngleTrack


@dataclass(frozen=True)
class ReferenceExcursions:
    active_sides: tuple[str, ...]
    excursions_deg: tuple[float, ...]
    exercise: str
    feature_version: str
    coordinate_profile: str


def measure_track_holds(
    attempt: AngleTrack,
    reference: ReferenceExcursions,
    received_mask: tuple[bool, ...],
    *,
    quality_status: str,
    config: PauseConfig = DEFAULT_PAUSE_CONFIG,
) -> AnglePause:
    """Consume an external gate state, never infer it or accept a missing one.

    P1/P3 must review any production equivalent. Boolean masks use P4's declared
    received-position convention only; expected capture slots are not guessed.
    """

    def unavailable(reason: str) -> AnglePause:
        return AnglePause("UNAVAILABLE", None, (), reason, config=config)

    if quality_status != "ASSESSABLE":
        return unavailable(
            "QUALITY_GATE_REJECTED" if quality_status == "UNASSESSABLE" else "QUALITY_UNAVAILABLE"
        )
    if any(
        getattr(attempt, field) != getattr(reference, field)
        for field in ("active_sides", "exercise", "feature_version", "coordinate_profile")
    ):
        return unavailable("INCOMPATIBLE_REFERENCE")
    if not isinstance(reference.excursions_deg, tuple):
        return unavailable("INVALID_REFERENCE")
    try:
        masked = mask_received_samples(
            attempt.samples, received_mask, expected_channels=len(attempt.active_sides)
        )
    except ReplayInputError as error:
        return unavailable(error.code)
    try:
        return measure_angle_holds(masked, reference.excursions_deg, config)
    except ReplayInputError as error:
        return unavailable(error.code)
    except ValueError:
        # Strict core errors are translated only at this internal candidate boundary.
        return unavailable("INVALID_REFERENCE_OR_CONFIG")
