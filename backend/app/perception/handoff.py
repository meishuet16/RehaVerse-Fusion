"""Quality-gated inputs for the session controller and original-time pause service."""

from dataclasses import dataclass

from app.contracts.models import (
    ExerciseId,
    FeatureResult,
    FeatureValue,
    FuzzyResult,
    PauseResult,
    PauseStatus,
    PoseSequence,
    QualityResult,
    QualityStatus,
    SequenceSource,
)
from app.perception.config import FeatureConfig, QualityConfig, default_quality_config
from app.perception.evidence import FrameEvidence, validate_with_evidence
from app.perception.features import SpatialFeatures, angle_series, extract_spatial_features
from app.perception.quality import validate_compatible_pair
from app.perception.reasoning import infer_crisp, infer_priority


@dataclass(frozen=True)
class PreparedPair:
    reference_quality: QualityResult
    attempt_quality: QualityResult
    reasons: tuple[str, ...]
    features: SpatialFeatures | None
    reference_angles: list[dict]
    attempt_angles: list[dict]
    reference_frame_evidence: tuple[FrameEvidence, ...] = ()
    attempt_frame_evidence: tuple[FrameEvidence, ...] = ()

    def feature_result(self, pause: PauseResult | None) -> FeatureResult | None:
        """Convert available measurements to the current P1 analysis contract."""
        if self.reasons or self.features is None:
            return None
        feature = self.features

        def spatial(value: float | None) -> FeatureValue:
            return FeatureValue(
                value=value,
                unit="degrees",
                start_ms=feature.attempt_start_ms,
                end_ms=feature.attempt_end_ms,
                uncertainty=feature.uncertainty,
            )

        measured = pause is not None and pause.status == PauseStatus.MEASURED
        return FeatureResult(
            range_deficit_deg=spatial(feature.range_deficit_deg),
            trunk_lean_deg=spatial(feature.trunk_lean_deg),
            reference_range_deg=FeatureValue(
                value=feature.reference_range_deg, unit="degrees", uncertainty=feature.uncertainty
            ),
            observed_range_deg=spatial(feature.observed_range_deg),
            pause_duration_ms=FeatureValue(
                value=pause.duration_ms if measured and pause else None,
                unit="milliseconds",
                start_ms=pause.start_ms if measured and pause else None,
                end_ms=pause.end_ms if measured and pause else None,
            ),
            extractor_version=feature.extractor_version,
        )

    def priorities(self, pause: PauseResult | None) -> tuple[FuzzyResult, FuzzyResult]:
        """Return fuzzy and crisp results. Only a measured pause can supply zero."""
        duration = pause.duration_ms if pause and pause.status == PauseStatus.MEASURED else None
        features = None if self.reasons else self.features
        fuzzy = infer_priority(features, pause_duration_ms=duration)
        crisp = infer_crisp(features, pause_duration_ms=duration)
        reasons = list(self.reasons)
        if features is not None:
            reasons.extend(features.reason_codes)
            if duration is None:
                reasons.append("PAUSE_UNAVAILABLE")
                if pause:
                    reasons.extend(pause.reason_codes)

        def explain(result: FuzzyResult) -> FuzzyResult:
            if result.priority is not None:
                return result
            return result.model_copy(update={"reason_codes": sorted(set(result.reason_codes + reasons))})

        return explain(fuzzy), explain(crisp)


def prepare_pair(
    reference: PoseSequence,
    attempt: PoseSequence,
    exercise_id: ExerciseId,
    *,
    feature_config: FeatureConfig | None = None,
    quality_config: QualityConfig | None = None,
    attempt_quality_config: QualityConfig | None = None,
) -> PreparedPair:
    """P1 checks reference approval and exercise binding before calling this service."""
    quality_config = quality_config or default_quality_config()
    attempt_quality_config = attempt_quality_config or quality_config
    reference_evidence = validate_with_evidence(reference, exercise_id, quality_config)
    attempt_evidence = validate_with_evidence(attempt, exercise_id, attempt_quality_config)
    ref = reference_evidence.quality
    current = attempt_evidence.quality
    reasons = validate_compatible_pair(reference, attempt)
    for name, sequence, quality, config in (
        ("REFERENCE", reference, ref, quality_config),
        ("ATTEMPT", attempt, current, attempt_quality_config),
    ):
        if quality.status != QualityStatus.ASSESSABLE:
            reasons.append(f"{name}_UNASSESSABLE")
        if sequence.source == SequenceSource.SYNTHETIC:
            continue
        metadata = sequence.camera_metadata
        if not metadata or not metadata.pipeline_version or not metadata.framing_protocol_revision:
            reasons.append(f"{name}_PROFILE_UNVERIFIED")
        if not metadata or metadata.requested_fps != config.nominal_fps:
            reasons.append(f"{name}_CADENCE_UNVERIFIED")
    if (reference.source == SequenceSource.SYNTHETIC) != (attempt.source == SequenceSource.SYNTHETIC):
        reasons.append("INCOMPATIBLE_SOURCE")
    if reasons:
        return PreparedPair(
            ref,
            current,
            tuple(reasons),
            None,
            [],
            [],
            reference_evidence.frames,
            attempt_evidence.frames,
        )
    features = extract_spatial_features(
        reference, attempt, (ref.valid_mask, current.valid_mask), feature_config
    )
    return PreparedPair(
        ref,
        current,
        (),
        features,
        angle_series(reference, ref.valid_mask, feature_config),
        angle_series(attempt, current.valid_mask, feature_config),
        reference_evidence.frames,
        attempt_evidence.frames,
    )
