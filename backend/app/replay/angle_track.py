"""Internal angle metadata and mapping; not an approved P1/P3 wire adapter."""

from dataclasses import dataclass

from app.replay.angle_inputs import AngleSample, validate_samples


@dataclass(frozen=True)
class AngleTrack:
    samples: tuple[AngleSample, ...]
    active_sides: tuple[str, ...]
    exercise: str
    feature_version: str
    coordinate_profile: str

    def __post_init__(self) -> None:
        if not isinstance(self.samples, tuple) or not isinstance(self.active_sides, tuple):
            raise ValueError("internal track containers must be immutable tuples")
        if self.exercise not in {"FORWARD_ARM_RAISE", "SHOULDER_ABDUCTION"}:
            raise ValueError("unsupported exercise")
        if self.active_sides not in {("LEFT",), ("RIGHT",), ("LEFT", "RIGHT")}:
            raise ValueError("angle channels must follow explicit LEFT then RIGHT order")
        if not self.feature_version.strip() or not self.coordinate_profile.strip():
            raise ValueError("feature version and coordinate profile required")
        if validate_samples(self.samples, allow_missing=True) != len(self.active_sides):
            raise ValueError("active sides must match angle channels")

    @property
    def position_to_frame_id(self) -> tuple[int, ...]:
        return tuple(s.frame_id for s in self.samples)


def require_compatible(reference: AngleTrack, attempt: AngleTrack) -> None:
    for field in ("active_sides", "exercise", "feature_version", "coordinate_profile"):
        if getattr(reference, field) != getattr(attempt, field):
            raise ValueError(f"incompatible {field}")
