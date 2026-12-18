"""Versioned, explicitly calibrated world-coordinate projection for replay."""

from __future__ import annotations

import math
from dataclasses import dataclass

from app.contracts.models import PoseSequence

JOINT_IDS = (11, 12, 13, 14, 15, 16, 23, 24)
EDGES = ((11, 12), (11, 13), (13, 15), (12, 14), (14, 16), (11, 23), (12, 24), (23, 24))


@dataclass(frozen=True)
class ProjectionProfile:
    """Fixed orthographic basis and bounds in metres, established outside this module."""

    version: str
    origin: tuple[float, float, float]
    horizontal: tuple[float, float, float]
    vertical: tuple[float, float, float]
    left: float
    right: float
    bottom: float
    top: float
    mirrored: bool = False
    minimum_visibility: float = 0.5

    def __post_init__(self) -> None:
        vectors = (self.origin, self.horizontal, self.vertical)
        if not self.version.strip() or any(len(v) != 3 for v in vectors):
            raise ValueError("A version and three-dimensional vectors are required")
        if not all(math.isfinite(x) for v in vectors for x in v):
            raise ValueError("Projection vectors must be finite")
        if not all(math.isfinite(x) for x in (self.left, self.right, self.bottom, self.top)):
            raise ValueError("Projection bounds must be finite")
        if self.left >= self.right or self.bottom >= self.top:
            raise ValueError("Projection bounds must have positive extent")
        h, v = self.horizontal, self.vertical
        if abs(math.hypot(*h) - 1) > 1e-6 or abs(math.hypot(*v) - 1) > 1e-6:
            raise ValueError("Projection axes must be unit vectors")
        if abs(sum(a * b for a, b in zip(h, v, strict=True))) > 1e-6:
            raise ValueError("Projection axes must be orthogonal")
        if not 0 <= self.minimum_visibility <= 1:
            raise ValueError("Visibility threshold must be between zero and one")


def project_sequence(
    sequence: PoseSequence,
    mask: list[bool],
    continuity: list[bool],
    profile: ProjectionProfile,
) -> list[dict]:
    """Project observed joints into P4 display frames without rescaling or filling gaps."""
    if sequence.coordinate_space != "WORLD_M":
        raise ValueError("Projection requires WORLD_M coordinates")
    if len(mask) != len(sequence.frames) or len(continuity) != len(sequence.frames):
        raise ValueError("Masks must align with received frames")
    if any(type(x) is not bool for x in (*mask, *continuity)):
        raise ValueError("Masks must contain booleans")
    rows = []
    for frame, usable, continuous in zip(sequence.frames, mask, continuity, strict=True):
        points = []
        landmarks = {point.id: point for point in frame.landmarks}
        if len(landmarks) != len(frame.landmarks):
            raise ValueError("Duplicate landmark IDs")
        if frame.detected and usable:
            for joint_id in JOINT_IDS:
                point = landmarks.get(joint_id)
                if point is None or point.visibility is None or point.visibility < profile.minimum_visibility:
                    continue
                if point.presence is not None and point.presence < profile.minimum_visibility:
                    continue
                xyz = (point.x, point.y, point.z)
                if not all(math.isfinite(x) for x in xyz):
                    continue
                relative = tuple(a - b for a, b in zip(xyz, profile.origin, strict=True))
                horizontal = sum(a * b for a, b in zip(relative, profile.horizontal, strict=True))
                vertical = sum(a * b for a, b in zip(relative, profile.vertical, strict=True))
                x = 100 * (horizontal - profile.left) / (profile.right - profile.left)
                y = 100 * (profile.top - vertical) / (profile.top - profile.bottom)
                if not (0 <= x <= 100 and 0 <= y <= 100):
                    continue
                points.append(
                    {"id": joint_id, "x": 100 - x if profile.mirrored else x, "y": y, "usable": True}
                )
        rows.append(
            {
                "frameId": frame.frame_index,
                "tMs": frame.t_ms,
                "points": points,
                "usable": bool(points) and usable and frame.detected,
                "continuousFromPrevious": continuous,
            }
        )
    return rows
