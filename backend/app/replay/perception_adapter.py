"""Provisional P3/P4 integration. No reference approval, auth, geometry or routes."""

import hashlib
import json
from dataclasses import asdict, dataclass, replace

from app.contracts.models import ExerciseId, FuzzyResult, PauseResult, PoseSequence
from app.perception import FeatureConfig, PreparedPair, default_quality_config, prepare_pair
from app.replay.angle_inputs import AngleSample, ReplayInputError
from app.replay.angle_track import AngleTrack
from app.replay.candidate_adapter import (
    CandidateAngleInput,
    CandidateReference,
    CandidateReplay,
    evaluate_angle_candidate,
)
from app.replay.track_pause import ReferenceExcursions

ADAPTER_VERSION = "p4-p3-adapter-v2-bound-provisional"


@dataclass(frozen=True)
class ReferenceBinding:
    reference_id: str
    revision: int
    approved: bool
    exercise: ExerciseId = ExerciseId.FORWARD_ARM_RAISE


@dataclass(frozen=True)
class IntegratedReplay:
    prepared: PreparedPair
    replay: CandidateReplay
    pause: PauseResult
    fuzzy: FuzzyResult
    crisp: FuzzyResult
    source_digest: str
    feature_config: FeatureConfig
    reference_binding: ReferenceBinding
    adapter_version: str = ADAPTER_VERSION


@dataclass(frozen=True)
class BoundPreparedPair:
    """Private integrity binding, not an authentication or reference approval token."""

    pair: PreparedPair
    source_digest: str
    prepared_digest: str


def _digest(value) -> str:
    return hashlib.sha256(
        json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
            default=lambda obj: obj.model_dump(mode="json"),
        ).encode()
    ).hexdigest()


def _source_digest(reference, attempt, exercise, config, binding):
    return _digest(
        {
            "binding_version": ADAPTER_VERSION,
            "reference": reference.model_dump(mode="json"),
            "attempt": attempt.model_dump(mode="json"),
            "exercise": exercise.value,
            "feature_config": asdict(config),
            "reference_binding": asdict(binding),
            "quality_config": asdict(default_quality_config()),
        }
    )


def prepare_bound_pair(reference, attempt, exercise, config, binding) -> BoundPreparedPair:
    # Snapshot mutable nested Pydantic lists before P3 reads them. Only one geometry pass.
    reference, attempt = reference.model_copy(deep=True), attempt.model_copy(deep=True)
    digest = _source_digest(reference, attempt, exercise, config, binding)
    pair = prepare_pair(reference, attempt, exercise, feature_config=config)
    return BoundPreparedPair(pair, digest, _digest(asdict(pair)))


def adapt_prepared(
    pair: BoundPreparedPair,
    reference: PoseSequence,
    attempt: PoseSequence,
    exercise: ExerciseId,
    config: FeatureConfig,
    binding: ReferenceBinding,
) -> IntegratedReplay:
    """Binding is a trusted P1 fact when available, never inferred from pose data.

    Strict timestamp policy intentionally rejects equal timestamps accepted by the
    shared draft. Full internal intervals survive alongside scalar shared endpoints.
    """
    if not isinstance(pair, BoundPreparedPair):
        raise ReplayInputError(
            "UNBOUND_PREPARED_PAIR", "use prepare_bound_pair or the single orchestration entry"
        )
    if pair.source_digest != _source_digest(
        reference, attempt, exercise, config, binding
    ) or pair.prepared_digest != _digest(asdict(pair.pair)):
        raise ReplayInputError(
            "SOURCE_BINDING_MISMATCH", "original inputs/configuration/prepared content changed"
        )
    source_digest = pair.source_digest
    pair = pair.pair
    if binding.exercise != exercise:
        raise ReplayInputError("INCOMPATIBLE_EXERCISE", "reference exercise binding differs")
    if config.active_sides != ("LEFT", "RIGHT"):
        raise ReplayInputError("BILATERAL_INPUT_REQUIRED", "explicit LEFT then RIGHT required")

    for sequence in (reference, attempt):
        if any(b.t_ms <= a.t_ms for a, b in zip(sequence.frames, sequence.frames[1:], strict=False)):
            raise ReplayInputError("NONINCREASING_TIMESTAMP", "P4 requires strictly increasing original time")

    def source(sequence, rows, quality):
        if pair.reasons or not rows:
            return None
        if len(rows) != len(sequence.frames) or len(quality.valid_mask) != len(rows):
            raise ReplayInputError("MASK_LENGTH_MISMATCH", "received positions must match")
        samples = []
        for frame, row, mask in zip(sequence.frames, rows, quality.valid_mask, strict=True):
            if row["frame_index"] != frame.frame_index or row["t_ms"] != frame.t_ms:
                raise ReplayInputError("MASK_FRAME_ASSOCIATION_MISMATCH", "original identity changed")
            if row["extractor_version"] != config.version:
                raise ReplayInputError("INCOMPATIBLE_PRODUCER_VERSION", "extractor changed")
            if type(row["valid"]) is not bool or (row["valid"] and not mask):
                raise ReplayInputError("INVALID_MASK", "producer validity conflicts with quality")
            angles = row["angles_deg"]
            values = tuple(angles[side] for side in config.active_sides) if row["valid"] and angles else None
            samples.append(AngleSample(frame.frame_index, frame.t_ms, values))
        track = AngleTrack(
            tuple(samples), config.active_sides, exercise.value, config.version, sequence.coordinate_space
        )
        return CandidateAngleInput(
            track,
            track.position_to_frame_id,
            tuple(quality.valid_mask),
            "RECEIVED_POSITION",
            "p3-received-position-v1-proposed",
            quality.status.value,
            quality.config_version,
            sequence.camera_metadata.pipeline_version
            if sequence.camera_metadata
            else "synthetic-landmark-producer-v1",
            binding.reference_id,
            binding.revision,
        )

    ref = source(reference, pair.reference_angles, pair.reference_quality)
    att = source(attempt, pair.attempt_angles, pair.attempt_quality)
    excursions = None
    if pair.features and all(side in pair.features.per_side for side in config.active_sides):
        values = tuple(pair.features.per_side[side].reference_deg for side in config.active_sides)
        if all(value is not None for value in values):
            excursions = ReferenceExcursions(
                config.active_sides, values, exercise.value, config.version, reference.coordinate_space
            )
    replay = evaluate_angle_candidate(
        CandidateReference(binding.reference_id, binding.revision, binding.approved, excursions), ref, att
    )
    if pair.reasons:
        reasons = tuple(
            dict.fromkeys(
                pair.reasons
                + tuple(
                    name + "_" + reason
                    for name, quality in (
                        ("REFERENCE", pair.reference_quality),
                        ("ATTEMPT", pair.attempt_quality),
                    )
                    for reason in quality.reason_codes
                )
            )
        )
        replay = replace(
            replay,
            reason_codes=reasons,
            alignment_reason_codes=reasons,
            pause=replace(replay.pause, reason=reasons[0]),
        )
    longest = replay.pause.longest_interval
    pause = PauseResult(
        status=replay.pause.status,
        duration_ms=replay.pause.duration_ms,
        start_ms=longest.start_ms if longest else None,
        end_ms=longest.end_ms if longest else None,
        reason_codes=list(dict.fromkeys(replay.reason_codes + replay.pause.reason_codes)),
        algorithm_version=replay.pause.algorithm_version,
    )
    fuzzy, crisp = pair.priorities(pause)
    return IntegratedReplay(pair, replay, pause, fuzzy, crisp, source_digest, config, binding)


def analyse_perception_pair(
    reference: PoseSequence,
    attempt: PoseSequence,
    exercise: ExerciseId,
    config: FeatureConfig,
    binding: ReferenceBinding,
) -> IntegratedReplay:
    pair = prepare_bound_pair(reference, attempt, exercise, config, binding)
    return adapt_prepared(pair, reference, attempt, exercise, config, binding)
