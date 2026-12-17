"""Internal angle metadata and mapping; not an approved P1/P3 wire adapter."""

from dataclasses import dataclass

from app.replay.angle_inputs import AngleSample, ReplayInputError, validate_samples


@dataclass(frozen=True)
class AngleTrack:
    samples: tuple[AngleSample, ...]
    active_sides: tuple[str, ...]
    exercise: str
    feature_version: str
    coordinate_profile: str

    def __post_init__(self) -> None:
        if not isinstance(self.samples, tuple) or not isinstance(self.active_sides, tuple):
            raise ReplayInputError("MUTABLE_TRACK", "internal track containers must be immutable tuples")
        if not isinstance(self.exercise, str) or self.exercise not in {
            "FORWARD_ARM_RAISE",
            "SHOULDER_ABDUCTION",
        }:
            raise ReplayInputError("UNSUPPORTED_EXERCISE", "unsupported exercise")
        if self.active_sides not in {("LEFT",), ("RIGHT",), ("LEFT", "RIGHT")}:
            raise ReplayInputError(
                "INVALID_ACTIVE_SIDES", "angle channels must follow explicit LEFT then RIGHT order"
            )
        if any(
            not isinstance(value, str) or not value.strip()
            for value in (self.feature_version, self.coordinate_profile)
        ):
            raise ReplayInputError("MISSING_METADATA", "feature version and coordinate profile required")
        validate_samples(self.samples, allow_missing=True, expected_channels=len(self.active_sides))

    @property
    def position_to_frame_id(self) -> tuple[int, ...]:
        return tuple(s.frame_id for s in self.samples)


def require_compatible(reference: AngleTrack, attempt: AngleTrack) -> None:
    for field in ("active_sides", "exercise", "feature_version", "coordinate_profile"):
        if getattr(reference, field) != getattr(attempt, field):
            raise ReplayInputError("INCOMPATIBLE_METADATA", f"incompatible {field}")
