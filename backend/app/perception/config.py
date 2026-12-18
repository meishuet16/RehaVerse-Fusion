"""Versioned P3 defaults. Numeric values are engineering seeds, not clinical thresholds."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Literal

_CONFIG_DIR = Path(__file__).with_name("configs")


def _read_config(name: str) -> dict[str, object]:
    with (_CONFIG_DIR / name).open(encoding="utf-8") as source:
        value = json.load(source)
    if not isinstance(value, dict):
        raise ValueError(f"{name} must contain a JSON object")
    return value


@dataclass(frozen=True)
class QualityConfig:
    version: str = "quality-p3-v0.3-draft"
    nominal_fps: float = 30.0
    minimum_visibility: float = 0.5
    minimum_presence: float = 0.5
    usable_ratio_threshold: float = 0.8
    minimum_usable_frames: int = 30
    minimum_valid_span_ms: float = 1_000.0
    maximum_unobserved_gap_ms: float = 250.0
    coordinate_space: str = "WORLD_M"
    required_landmark_ids: tuple[int, ...] = (11, 12, 13, 14, 15, 16, 23, 24)

    def __post_init__(self) -> None:
        if not math.isfinite(self.nominal_fps) or self.nominal_fps <= 0:
            raise ValueError("nominal_fps must be positive")
        if not 0 <= self.usable_ratio_threshold <= 1:
            raise ValueError("usable_ratio_threshold must be in [0, 1]")
        if not 0 <= self.minimum_visibility <= 1 or not 0 <= self.minimum_presence <= 1:
            raise ValueError("landmark thresholds must be in [0, 1]")
        if (
            self.minimum_usable_frames < 1
            or not math.isfinite(self.minimum_valid_span_ms)
            or self.minimum_valid_span_ms < 0
        ):
            raise ValueError("minimum sample constraints are invalid")
        if not math.isfinite(self.maximum_unobserved_gap_ms) or self.maximum_unobserved_gap_ms <= 0:
            raise ValueError("maximum_unobserved_gap_ms must be positive")


@lru_cache(maxsize=1)
def default_quality_config() -> QualityConfig:
    value = _read_config("quality_gate.json")
    return QualityConfig(
        version=str(value["version"]),
        nominal_fps=float(value["nominal_fps"]),
        minimum_visibility=float(value["minimum_visibility"]),
        minimum_presence=float(value["minimum_presence"]),
        usable_ratio_threshold=float(value["usable_ratio_threshold"]),
        minimum_usable_frames=int(value["minimum_usable_frames"]),
        minimum_valid_span_ms=float(value["minimum_valid_span_ms"]),
        maximum_unobserved_gap_ms=float(value["maximum_unobserved_gap_ms"]),
        coordinate_space=str(value["coordinate_space"]),
        required_landmark_ids=tuple(int(item) for item in value["required_landmark_ids"]),
    )


@dataclass(frozen=True)
class FeatureConfig:
    version: str = "geometry-default-v0.2"
    active_sides: tuple[Literal["LEFT", "RIGHT"], ...] = ("LEFT", "RIGHT")
    joint_map: tuple[tuple[str, int, int, int], ...] = (
        ("LEFT", 11, 13, 23),
        ("RIGHT", 12, 14, 24),
    )
    up_vector: tuple[float, float, float] | None = None

    def __post_init__(self) -> None:
        if (
            not self.active_sides
            or len(set(self.active_sides)) != len(self.active_sides)
            or any(side not in ("LEFT", "RIGHT") for side in self.active_sides)
        ):
            raise ValueError("active_sides must contain LEFT and/or RIGHT")
        sides = [entry[0] for entry in self.joint_map]
        if len(sides) != len(set(sides)) or not set(self.active_sides).issubset(sides):
            raise ValueError("joint_map must map each active side exactly once")
        if self.up_vector is not None:
            if len(self.up_vector) != 3 or not all(math.isfinite(component) for component in self.up_vector):
                raise ValueError("up_vector must contain three finite components")
            norm = sum(component * component for component in self.up_vector) ** 0.5
            if not math.isfinite(norm) or norm == 0:
                raise ValueError("up_vector must be non-degenerate")


@lru_cache(maxsize=1)
def default_feature_config() -> FeatureConfig:
    value = _read_config("spatial_features.json")
    vector = value.get("up_vector")
    return FeatureConfig(
        version=str(value["version"]),
        active_sides=tuple(value["active_sides"]),  # type: ignore[arg-type]
        joint_map=tuple(
            (side, int(joints["shoulder"]), int(joints["elbow"]), int(joints["hip"]))
            for side, joints in value["joint_map"].items()
        ),
        up_vector=tuple(float(component) for component in vector) if vector is not None else None,
    )


@dataclass(frozen=True)
class FuzzyConfig:
    version: str = "mamdani-p3-v0.2-default"
    range_breakpoints: tuple[float, float, float] = (5.0, 15.0, 30.0)
    lean_breakpoints: tuple[float, float, float] = (3.0, 8.0, 15.0)
    pause_breakpoints: tuple[float, float, float] = (200.0, 800.0, 1_500.0)
    output_points: int = 101
    output_low_boundary: float = 100.0 / 3.0
    output_high_boundary: float = 200.0 / 3.0

    def __post_init__(self) -> None:
        for breakpoints in (self.range_breakpoints, self.lean_breakpoints, self.pause_breakpoints):
            if not all(math.isfinite(value) for value in breakpoints) or not (
                0 <= breakpoints[0] < breakpoints[1] < breakpoints[2]
            ):
                raise ValueError("fuzzy breakpoints must be strictly increasing")
        if self.output_points < 2:
            raise ValueError("output_points must be at least 2")
        if not (0 <= self.output_low_boundary < self.output_high_boundary <= 100):
            raise ValueError("output boundaries must be ordered in [0, 100]")


@lru_cache(maxsize=1)
def default_fuzzy_config() -> FuzzyConfig:
    value = _read_config("fuzzy_rules_default.json")
    inputs = value["inputs"]
    output = value["output"]
    assert isinstance(inputs, dict) and isinstance(output, dict)
    range_values = inputs["range_deficit_deg"]
    lean_values = inputs["trunk_lean_deg"]
    pause_values = inputs["pause_duration_ms"]
    assert isinstance(range_values, dict) and isinstance(lean_values, dict) and isinstance(pause_values, dict)
    return FuzzyConfig(
        version=str(value["version"]),
        range_breakpoints=(float(range_values["a"]), float(range_values["b"]), float(range_values["c"])),
        lean_breakpoints=(float(lean_values["a"]), float(lean_values["b"]), float(lean_values["c"])),
        pause_breakpoints=(float(pause_values["a"]), float(pause_values["b"]), float(pause_values["c"])),
        output_low_boundary=float(output["low_boundary"]),
        output_high_boundary=float(output["high_boundary"]),
        output_points=int(output["universe"][1] / output["universe"][2]) + 1,
    )


@dataclass(frozen=True)
class CrispConfig:
    version: str = "crisp-p3-v0.2-default"
    range_threshold_deg: float = 15.0
    lean_threshold_deg: float = 8.0
    pause_threshold_ms: float = 800.0

    def __post_init__(self) -> None:
        thresholds = (self.range_threshold_deg, self.lean_threshold_deg, self.pause_threshold_ms)
        if any(not math.isfinite(value) or value < 0 for value in thresholds):
            raise ValueError("crisp thresholds must be finite and nonnegative")


@lru_cache(maxsize=1)
def default_crisp_config() -> CrispConfig:
    value = _read_config("crisp_thresholds.json")
    thresholds = value["thresholds"]
    assert isinstance(thresholds, dict)
    range_value = thresholds["range_deficit_deg"]
    lean_value = thresholds["trunk_lean_deg"]
    pause_value = thresholds["pause_duration_ms"]
    assert isinstance(range_value, dict) and isinstance(lean_value, dict) and isinstance(pause_value, dict)
    return CrispConfig(
        version=str(value["version"]),
        range_threshold_deg=float(range_value["value"]),
        lean_threshold_deg=float(lean_value["value"]),
        pause_threshold_ms=float(pause_value["value"]),
    )
