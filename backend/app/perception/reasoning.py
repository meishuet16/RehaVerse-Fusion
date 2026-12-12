"""Explainable Mamdani reasoning and the separate crisp baseline."""

from __future__ import annotations

import json
import math
from collections.abc import Mapping
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.contracts.models import FiredRule, FuzzyResult, ReviewPriority
from app.perception.config import CrispConfig, FuzzyConfig, default_crisp_config, default_fuzzy_config

_TERMS = ("LOW", "MODERATE", "HIGH")


def _value(features: Any, name: str, explicit: float | None = None) -> float | None:
    if explicit is not None:
        result: Any = explicit
    elif isinstance(features, Mapping):
        result = features.get(name)
    else:
        result = getattr(features, name, None)
    if hasattr(result, "value"):
        result = result.value
    if result is None:
        return None
    try:
        number = float(result)
    except (TypeError, ValueError):
        return None
    return number


def _memberships(value: float, breakpoints: tuple[float, float, float]) -> dict[str, float]:
    a, b, c = breakpoints
    low = 1.0 if value <= a else max(0.0, (b - value) / (b - a)) if value < b else 0.0
    moderate = (
        0.0 if value <= a or value >= c else (value - a) / (b - a) if value <= b else (c - value) / (c - b)
    )
    high = 0.0 if value <= b else min(1.0, (value - b) / (c - b)) if value < c else 1.0
    return {"LOW": low, "MODERATE": moderate, "HIGH": high}


def _rules(input_names: tuple[str, ...]) -> list[tuple[str, tuple[str, ...], ReviewPriority]]:
    prefix = "R" if len(input_names) == 3 else "M"
    return _configured_rules(prefix)


@lru_cache(maxsize=2)
def _configured_rules(prefix: str) -> list[tuple[str, tuple[str, ...], ReviewPriority]]:
    path = Path(__file__).with_name("configs") / "fuzzy_rules_default.json"
    with path.open(encoding="utf-8") as source:
        config = json.load(source)
    rule_list = config["rules"] if prefix == "R" else config["m07"]["rules"]
    return [
        (str(rule["id"]), tuple(rule["antecedents"]), ReviewPriority(rule["consequent"]))
        for rule in rule_list
    ]


def _output_membership(priority: ReviewPriority, z: float) -> float:
    if priority is ReviewPriority.LOW:
        return max(0.0, (50.0 - z) / 50.0) if z <= 50.0 else 0.0
    if priority is ReviewPriority.MEDIUM:
        return z / 50.0 if z <= 50.0 else (100.0 - z) / 50.0
    return 0.0 if z <= 50.0 else min(1.0, (z - 50.0) / 50.0)


def _mamdani(
    values: tuple[float, ...],
    breakpoints: tuple[tuple[float, float, float], ...],
    *,
    version: str,
    rule_prefix: str,
    input_names: tuple[str, ...],
    low_boundary: float = 100.0 / 3.0,
    high_boundary: float = 200.0 / 3.0,
    output_points: int = 101,
) -> FuzzyResult:
    if any(not math.isfinite(value) or value < 0 for value in values):
        return FuzzyResult(priority=None, rule_version=version, reason_codes=["INVALID_FEATURE_VALUE"])
    fuzzy_values = [_memberships(value, limits) for value, limits in zip(values, breakpoints, strict=True)]
    fired: list[FiredRule] = []
    aggregate = [0.0] * output_points
    denominator_scale = output_points - 1
    for rule_id, terms, consequent in _rules(input_names):
        if not rule_id.startswith(rule_prefix):
            continue
        strength = min(fuzzy_values[index][term] for index, term in enumerate(terms))
        if strength <= 0:
            continue
        antecedents = [
            f"{name} is {term.lower()} (membership={fuzzy_values[index][term]:.3f})"
            for index, (name, term) in enumerate(zip(input_names, terms, strict=True))
        ]
        fired.append(FiredRule(rule_id=rule_id, strength=strength, antecedents=antecedents))
        for point in range(output_points):
            z = 100.0 * point / denominator_scale
            aggregate[point] = max(aggregate[point], min(strength, _output_membership(consequent, z)))

    denominator = sum(aggregate)
    if denominator <= 0:
        return FuzzyResult(
            priority=None,
            fired_rules=fired,
            rule_version=version,
            reason_codes=["NO_RULE_FIRED"],
        )
    centroid = (
        sum((100.0 * point / denominator_scale) * value for point, value in enumerate(aggregate))
        / denominator
    )
    priority = (
        ReviewPriority.LOW
        if centroid < low_boundary
        else ReviewPriority.MEDIUM
        if centroid < high_boundary
        else ReviewPriority.HIGH
    )
    return FuzzyResult(priority=priority, fired_rules=fired, rule_version=version)


def infer_priority(
    features: Any,
    rule_config: FuzzyConfig | None = None,
    *,
    pause_duration_ms: float | None = None,
) -> FuzzyResult:
    """Infer review priority only when all three measured inputs are available."""
    rule_config = rule_config or default_fuzzy_config()
    names = ("range_deficit_deg", "trunk_lean_deg", "pause_duration_ms")
    values = (
        _value(features, names[0]),
        _value(features, names[1]),
        _value(features, names[2], pause_duration_ms),
    )
    if any(value is None for value in values):
        return FuzzyResult(
            priority=None,
            rule_version=rule_config.version,
            reason_codes=["MISSING_REQUIRED_FEATURE"],
        )
    return _mamdani(
        values,  # type: ignore[arg-type]
        (rule_config.range_breakpoints, rule_config.lean_breakpoints, rule_config.pause_breakpoints),
        version=rule_config.version,
        rule_prefix="R",
        input_names=names,
        low_boundary=rule_config.output_low_boundary,
        high_boundary=rule_config.output_high_boundary,
        output_points=rule_config.output_points,
    )


def infer_crisp(
    features: Any,
    crisp_config: CrispConfig | None = None,
    *,
    pause_duration_ms: float | None = None,
) -> FuzzyResult:
    """Return the fixed per-feature threshold baseline as the same priority enum."""
    crisp_config = crisp_config or default_crisp_config()
    inputs = (
        ("range_deficit_deg", _value(features, "range_deficit_deg"), crisp_config.range_threshold_deg),
        ("trunk_lean_deg", _value(features, "trunk_lean_deg"), crisp_config.lean_threshold_deg),
        (
            "pause_duration_ms",
            _value(features, "pause_duration_ms", pause_duration_ms),
            crisp_config.pause_threshold_ms,
        ),
    )
    if any(value is None for _, value, _ in inputs):
        return FuzzyResult(
            priority=None,
            rule_version=crisp_config.version,
            reason_codes=["MISSING_REQUIRED_FEATURE"],
        )
    values = [(name, float(value), threshold) for name, value, threshold in inputs]
    if any(not math.isfinite(value) or value < 0 for _, value, _ in values):
        return FuzzyResult(
            priority=None,
            rule_version=crisp_config.version,
            reason_codes=["INVALID_FEATURE_VALUE"],
        )
    deviations = [name for name, value, threshold in values if value >= threshold]
    priority = (
        ReviewPriority.LOW
        if not deviations
        else ReviewPriority.MEDIUM
        if len(deviations) == 1
        else ReviewPriority.HIGH
    )
    return FuzzyResult(
        priority=priority,
        rule_version=crisp_config.version,
        reason_codes=["CRISP_DEVIATIONS:" + ",".join(deviations)] if deviations else [],
    )


@lru_cache(maxsize=2)
def _study_config(filename: str) -> dict[str, Any]:
    with (Path(__file__).with_name("configs") / filename).open(encoding="utf-8") as source:
        return json.load(source)["m07"]


def infer_m07_fuzzy(range_deficit_deg: float | None, trunk_lean_deg: float | None) -> FuzzyResult:
    """Two-input m07 rule study. Pause is intentionally absent, never imputed as zero."""
    config = _study_config("fuzzy_rules_default.json")
    version = config["version"]
    if range_deficit_deg is None or trunk_lean_deg is None:
        return FuzzyResult(priority=None, rule_version=version, reason_codes=["MISSING_REQUIRED_FEATURE"])
    if any(not math.isfinite(value) or value < 0 for value in (range_deficit_deg, trunk_lean_deg)):
        return FuzzyResult(priority=None, rule_version=version, reason_codes=["INVALID_FEATURE_VALUE"])
    return _mamdani(
        (range_deficit_deg, trunk_lean_deg),
        tuple(tuple(config["breakpoints"][name]) for name in ("range_deficit_deg", "trunk_lean_deg")),
        version=version,
        rule_prefix="M",
        input_names=("range_deficit_deg", "trunk_lean_deg"),
    )


def infer_m07_crisp(range_deficit_deg: float | None, trunk_lean_deg: float | None) -> FuzzyResult:
    """Two-input m07 crisp baseline, with the same eligibility and no pause input."""
    config = _study_config("crisp_thresholds.json")
    version = config["version"]
    if range_deficit_deg is None or trunk_lean_deg is None:
        return FuzzyResult(priority=None, rule_version=version, reason_codes=["MISSING_REQUIRED_FEATURE"])
    if any(not math.isfinite(value) or value < 0 for value in (range_deficit_deg, trunk_lean_deg)):
        return FuzzyResult(priority=None, rule_version=version, reason_codes=["INVALID_FEATURE_VALUE"])
    deviations = []
    if range_deficit_deg >= config["thresholds"]["range_deficit_deg"]:
        deviations.append("range_deficit_deg")
    if trunk_lean_deg >= config["thresholds"]["trunk_lean_deg"]:
        deviations.append("trunk_lean_deg")
    priority = (
        ReviewPriority.LOW
        if not deviations
        else ReviewPriority.MEDIUM
        if len(deviations) == 1
        else ReviewPriority.HIGH
    )
    return FuzzyResult(
        priority=priority,
        rule_version=version,
        reason_codes=["CRISP_DEVIATIONS:" + ",".join(deviations)] if deviations else [],
    )
