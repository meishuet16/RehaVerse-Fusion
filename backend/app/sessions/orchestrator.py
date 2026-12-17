"""Assembles one source-labelled analysis from the existing P3 and P4 services. Owner: P1.

Order: P3 quality gate on reference and attempt, and only if both pass: P3 features,
P4 original-time pause and DTW, P3 fuzzy priority (through P4's bound adapter). This module
holds no geometry, threshold or alignment logic of its own, and does no persistence.
"""

from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass, replace
from typing import Any

from app.contracts.models import ExerciseId, QualityResult, QualityStatus
from app.core.errors import AppError
from app.core.shared_contract import shared
from app.db.helpers import new_id
from app.perception import default_feature_config, default_quality_config, validate_sequence
from app.references import sequences
from app.references.service import StoredReference
from app.replay.angle_inputs import ReplayInputError
from app.replay.perception_adapter import ReferenceBinding, adapt_prepared, prepare_bound_pair

logger = logging.getLogger("rehaverse.orchestrator")

NOT_RUN = "not-run"


@dataclass(frozen=True)
class Outcome:
    status: str
    view: Any  # shared v1 AnalysisView
    summary: dict[str, Any]


def check_submission(reference: StoredReference, attempt: Any) -> None:
    """Reject an attempt that cannot belong to this reference's capture profile."""
    sequences.check_bounds(attempt)
    reasons = [
        code
        for field, code in (
            ("coordinate_version", "INCOMPATIBLE_COORDINATE_VERSION"),
            ("pipeline_version", "INCOMPATIBLE_PIPELINE_VERSION"),
            ("framing_revision", "INCOMPATIBLE_FRAMING_PROFILE"),
        )
        if getattr(attempt, field) != getattr(reference.sequence, field)
    ]
    if reasons:
        raise AppError(
            "INVALID_DATA",
            "The attempt was recorded with a different capture profile than the reference.",
            status_code=422,
            details={"reason_codes": reasons},
        )


def analyse(session_id: str, reference: StoredReference, attempt: Any) -> Outcome:
    analysis_id = new_id()
    binding = shared.Binding(
        session_id=session_id,
        analysis_id=analysis_id,
        reference_id=reference.reference_id,
        reference_revision=reference.revision,
        exercise_id=reference.exercise_id,
    )
    exercise = ExerciseId(reference.exercise_id)
    ref_pose = sequences.to_pose_sequence(reference.sequence, reference.capture_fps)
    att_pose = sequences.to_pose_sequence(attempt, reference.capture_fps)
    quality_config = default_quality_config()
    ref_quality = validate_sequence(ref_pose, exercise, quality_config)
    att_quality = validate_sequence(att_pose, exercise, quality_config)

    gate_reasons = [
        f"{name}_{code}"
        for name, quality in (("REFERENCE", ref_quality), ("ATTEMPT", att_quality))
        if quality.status != QualityStatus.ASSESSABLE
        for code in ["UNASSESSABLE", *quality.reason_codes]
    ]
    bound = result = None
    failure: list[str] = []
    if not gate_reasons:
        feature_config = replace(default_feature_config(), up_vector=reference.up_vector)
        fact = ReferenceBinding(reference.reference_id, reference.revision, True, exercise)
        try:
            bound = prepare_bound_pair(ref_pose, att_pose, exercise, feature_config, fact)
            # P3 also rejects incompatible source, profile or cadence before any features.
            gate_reasons = list(bound.pair.reasons)
            if not gate_reasons:
                result = adapt_prepared(bound, ref_pose, att_pose, exercise, feature_config, fact)
        except ReplayInputError as error:
            failure = ["ANALYSIS_COMPONENT_FAILED", error.code]
        except Exception as error:  # noqa: BLE001 - a partial failure must become an explicit state
            logger.error("analysis_component_failed", extra={"error_type": type(error).__name__})
            failure = ["ANALYSIS_COMPONENT_FAILED"]

    features = bound.pair.features if bound and not gate_reasons else None
    if gate_reasons:
        status, reasons = "UNASSESSABLE", gate_reasons
    elif result is None:
        status, reasons = "ANALYSIS_INCOMPLETE", failure
    else:
        reasons = list(result.replay.reason_codes)
        if result.fuzzy.priority is None:
            reasons += result.fuzzy.reason_codes
        complete = result.replay.status == "AVAILABLE" and result.fuzzy.priority is not None
        status = "ANALYSED" if complete else "ANALYSIS_INCOMPLETE"
    reasons = list(dict.fromkeys(reasons))

    pause = _pause(result, reasons)
    alignment = _alignment(result, reasons)
    feature_version = features.extractor_version if features else NOT_RUN
    calibration = f"reference:{reference.reference_id}@{reference.revision}" if reference.up_vector else None
    statements = _statements(analysis_id, features, pause, result)
    view = shared.AnalysisView(
        binding=binding,
        reference=reference.sequence,
        attempt=attempt,
        reference_quality=_quality(reference.sequence, ref_quality),
        attempt_quality=_quality(attempt, att_quality),
        features=[
            shared.Feature(
                side=side, reference_excursion_deg=f.reference_deg, attempt_excursion_deg=f.observed_deg
            )
            for side, f in (features.per_side.items() if features else ())
        ],
        trunk_lean_abs_deg=features.trunk_lean_deg if features else None,
        trunk_lean_rel_deg=features.trunk_lean_difference_deg if features else None,
        feature_version=feature_version,
        calibration_version=calibration,
        pause=pause,
        alignment=alignment,
        priority=result.fuzzy.priority if result else None,
        fired_rules=[
            shared.FiredRule(rule_id=r.rule_id, strength=r.strength, version=result.fuzzy.rule_version)
            for r in (result.fuzzy.fired_rules if result else ())
        ],
        statements=statements,
        reason_codes=reasons,
        prepared=shared.PreparedInputs(
            binding=binding,
            reference_angles=_angle_rows(bound.pair.reference_angles) if result else [],
            attempt_angles=_angle_rows(bound.pair.attempt_angles) if result else [],
            feature_version=feature_version,
            calibration_version=calibration,
            source_digest=bound.source_digest if bound else _digest(reference.sequence, attempt),
            prepared_digest=bound.prepared_digest if bound else NOT_RUN,
            reason_codes=reasons if not result else [],
        ),
        profile=_profile(reference),
    )
    summary = {
        "reason_codes": reasons,
        "input_source": attempt.source,
        "reference_quality": _counts(ref_quality),
        "attempt_quality": _counts(att_quality),
        "reference_trunk_lean_deg": features.reference_trunk_lean_deg if features else None,
    }
    return Outcome(status=status, view=view, summary=summary)


def _digest(reference: Any, attempt: Any) -> str:
    content = sequences.dump(reference) + "\n" + sequences.dump(attempt)
    return hashlib.sha256(content.encode()).hexdigest()


def _counts(quality: QualityResult) -> dict[str, Any]:
    return quality.model_dump(mode="json", exclude={"valid_mask"})


def _quality(sequence: Any, quality: QualityResult) -> Any:
    ids = [frame.frame_index for frame in sequence.frames]
    limit = default_quality_config().maximum_unobserved_gap_ms
    gaps, broken = [], False
    for position, frame in enumerate(sequence.frames):
        if position and frame.t_ms - sequence.frames[position - 1].t_ms > limit:
            broken = True
        if not quality.valid_mask[position]:
            broken = True
        else:
            if broken and position:
                gaps.append(frame.frame_index)
            broken = False
    return shared.Quality(
        status=quality.status.value,
        received_frame_ids=ids,
        valid_mask=quality.valid_mask,
        reason_codes=quality.reason_codes,
        config_version=quality.config_version,
        gap_before_ids=gaps,
    )


def _angle_rows(rows: list[dict]) -> list[Any]:
    return [
        shared.AngleRow(
            frame_index=row["frame_index"],
            t_ms=row["t_ms"],
            left_deg=row["angles_deg"]["LEFT"] if row["valid"] else None,
            right_deg=row["angles_deg"]["RIGHT"] if row["valid"] else None,
            extractor_version=row["extractor_version"],
        )
        for row in rows
    ]


def _pause(result: Any, reasons: list[str]) -> Any:
    if result is None:
        return shared.Pause(
            status="UNAVAILABLE",
            longest_ms=None,
            intervals=[],
            reason_codes=reasons or ["ANALYSIS_COMPONENT_FAILED"],
            algorithm_version=NOT_RUN,
            config_version=NOT_RUN,
        )
    pause = result.replay.pause
    measured = pause.status == "MEASURED"
    return shared.Pause(
        status="MEASURED" if measured else "UNAVAILABLE",
        longest_ms=pause.duration_ms if measured else None,
        intervals=[
            shared.PauseInterval(
                start_frame_id=i.start_frame_id,
                end_frame_id=i.end_frame_id,
                start_ms=i.start_ms,
                end_ms=i.end_ms,
            )
            for i in pause.intervals
        ],
        reason_codes=list(pause.reason_codes) or ([] if measured else ["PAUSE_UNAVAILABLE"]),
        algorithm_version=pause.algorithm_version,
        config_version=pause.config.config_version,
    )


def _alignment(result: Any, reasons: list[str]) -> Any:
    alignment = result.replay.alignment if result else None
    if alignment is None:
        codes = list(result.replay.alignment_reason_codes) if result else reasons
        return shared.Alignment(
            status="UNAVAILABLE",
            pairs=[],
            raw_cost_deg=None,
            mean_cost_deg=None,
            reference_gap_before_ids=[],
            attempt_gap_before_ids=[],
            algorithm_version=NOT_RUN,
            config_version=NOT_RUN,
            reason_codes=codes,
        )
    return shared.Alignment(
        status=result.replay.alignment_status,
        pairs=list(alignment.frame_pairs),
        raw_cost_deg=alignment.raw_cost_deg,
        mean_cost_deg=alignment.mean_path_cost_deg,
        reference_gap_before_ids=list(alignment.reference_gap_before_ids),
        attempt_gap_before_ids=list(alignment.attempt_gap_before_ids),
        algorithm_version=alignment.algorithm_version,
        config_version=alignment.config.config_version,
        reason_codes=list(result.replay.alignment_reason_codes),
    )


def _statements(analysis_id: str, features: Any, pause: Any, result: Any) -> list[Any]:
    """Only statements backed by a value that was actually produced. No learned source exists."""
    if result is None or features is None:
        return []

    def feature_ref(field: str, version: str) -> Any:
        return shared.SourceRef(kind="feature", id=analysis_id, field=field, version=version, resolved=True)

    statements = []

    def add(source: str, text: str, refs: list[Any], uncertainty: str | None) -> None:
        statements.append(
            shared.Statement(
                statement_id=new_id(), source=source, text=text, source_refs=refs, uncertainty=uncertainty
            )
        )

    version = features.extractor_version
    for side, value in features.per_side.items():
        if value.observed_deg is not None and value.reference_deg is not None:
            add(
                "MEASURED",
                f"{side.capitalize()} arm: estimated excursion {value.observed_deg:.0f}° "
                f"(reference {value.reference_deg:.0f}°).",
                [feature_ref(f"features.{side}.attempt_excursion_deg", version)],
                features.uncertainty,
            )
    if features.trunk_lean_deg is not None:
        add(
            "MEASURED",
            f"Estimated trunk tilt relative to calibrated vertical: {features.trunk_lean_deg:.0f}°.",
            [feature_ref("trunk_lean_abs_deg", version)],
            features.uncertainty,
        )
    if pause.status == "MEASURED":
        add(
            "MEASURED",
            f"Longest hold during the movement: {pause.longest_ms / 1000:.1f} s.",
            [feature_ref("pause.longest_ms", pause.algorithm_version)],
            "Measured on the original capture timestamps with uncalibrated engineering defaults.",
        )
    if result.fuzzy.priority is not None:
        add(
            "FUZZY_RULE",
            f"Suggested review priority: {result.fuzzy.priority.value}.",
            [
                shared.SourceRef(
                    kind="rule", id=rule.rule_id, field=None, version=result.fuzzy.rule_version, resolved=True
                )
                for rule in result.fuzzy.fired_rules
            ],
            "A review priority from rules. It is not a diagnosis or a safety judgement.",
        )
    return statements


def _profile(reference: StoredReference) -> Any:
    config = default_feature_config()
    joints = {side: (shoulder, elbow, hip) for side, shoulder, elbow, hip in config.joint_map}

    def triplet(side: str) -> Any:
        shoulder, elbow, hip = joints[side]
        return shared.JointTriplet(shoulder=shoulder, elbow=elbow, hip=hip)

    return shared.CalibrationProfile(
        version=f"reference-profile:{reference.reference_id}@{reference.revision}",
        exercise_id=reference.exercise_id,
        coordinate_version=reference.sequence.coordinate_version,
        pipeline_version=reference.sequence.pipeline_version,
        framing_revision=reference.sequence.framing_revision,
        left=triplet("LEFT"),
        right=triplet("RIGHT"),
        up_vector=reference.up_vector,
        display_edges=[],
        projection_version=None,
        display_mirrored=False,
    )
