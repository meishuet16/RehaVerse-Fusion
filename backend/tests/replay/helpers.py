"""Read existing shared synthetic angle fixtures without generating/copying them."""

import json
from dataclasses import dataclass
from pathlib import Path

from app.replay.angle_inputs import AngleSample

ROOT = Path(__file__).resolve().parents[3]


@dataclass(frozen=True)
class SyntheticAngleInput:
    samples: tuple[AngleSample, ...]
    active_sides: tuple[str, ...]
    provenance: str


def load_synthetic_angles(name: str, *, bilateral: bool = False) -> SyntheticAngleInput:
    if name not in {"angle_reference_61.json", "angle_paused_106.json"}:
        raise ValueError("only the two existing approved synthetic angle fixture files are supported")
    fixture = json.loads((ROOT / "fixtures/synthetic" / name).read_text(encoding="utf-8"))
    if fixture["kind"] != "SYNTHETIC" or fixture["level"] != "ANGLE_SEQUENCE":
        raise ValueError("expected explicitly synthetic angle-level inputs")
    sides = ("LEFT", "RIGHT") if bilateral else ("LEFT",)
    samples = tuple(
        AngleSample(i, t, (angle,) * len(sides))
        for i, (t, angle) in enumerate(zip(fixture["t_ms"], fixture["angles_deg"], strict=True))
    )
    return SyntheticAngleInput(
        samples,
        sides,
        "SYNTHETIC ONLY; equal LEFT/RIGHT channels are test replication, not measured bilateral motion"
        if bilateral
        else "SYNTHETIC ONLY; one scalar test channel explicitly labelled LEFT",
    )
