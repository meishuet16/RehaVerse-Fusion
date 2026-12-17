"""P4-INTERNAL angle candidate boundary, NOT a PoseSequence or approved C0 service.

No landmark geometry, gate calculation, cadence inference, auth or public route.
P1/P3 must supply/review equivalent server-derived facts before any integration.
"""

from dataclasses import dataclass, replace

from app.replay.angle_dtw import DEFAULT_DTW_CONFIG, AngleAlignment, DtwConfig
from app.replay.angle_inputs import ReplayInputError, finite_number, input_readiness, mask_received_samples
from app.replay.angle_pause import DEFAULT_PAUSE_CONFIG, AnglePause, PauseConfig
from app.replay.angle_track import AngleTrack, require_compatible
from app.replay.track_alignment import align_tracks
from app.replay.track_pause import ReferenceExcursions, measure_track_holds

CANDIDATE_VERSION = "p4-internal-angle-candidate-v1"


@dataclass(frozen=True)
class CandidateReference:
    reference_id: str
    revision: int
    approved: bool
    excursions: ReferenceExcursions | None


@dataclass(frozen=True)
class CandidateAngleInput:
    track: AngleTrack | None
    mask_frame_ids: tuple[int, ...]
    received_mask: tuple[bool, ...]
    mask_basis: str
    mask_policy_version: str
    quality_status: str
    quality_config_version: str
    pipeline_version: str
    reference_id: str
    reference_revision: int


@dataclass(frozen=True)
class CandidateReplay:
    status: str
    pause: AnglePause
    alignment_status: str
    alignment: AngleAlignment | None
    alignment_reason_codes: tuple[str, ...]
    reason_codes: tuple[str, ...]
    pause_config: PauseConfig
    alignment_config: DtwConfig
    candidate_version: str = CANDIDATE_VERSION
    contract_status: str = "INTERNAL_NOT_C0_APPROVED"
    reference_id: str | None = None
    reference_revision: int | None = None
    producer_versions: tuple[tuple[str, str], ...] = ()


def evaluate_angle_candidate(
    binding: CandidateReference | None,
    reference: CandidateAngleInput | None,
    attempt: CandidateAngleInput | None,
    *,
    pause_config: PauseConfig = DEFAULT_PAUSE_CONFIG,
    alignment_config: DtwConfig = DEFAULT_DTW_CONFIG,
) -> CandidateReplay:
    """Consume extracted bilateral angles; preserve source IDs/times and positional masks.

    Gate/approval values are external input facts, never computed or authenticated
    here. This function must not be exposed as accepting client analysis/role flags.
    """

    def unavailable(code: str) -> CandidateReplay:
        return CandidateReplay(
            "UNAVAILABLE",
            AnglePause("UNAVAILABLE", None, (), code, config=pause_config),
            "UNAVAILABLE",
            None,
            (code,),
            (code,),
            pause_config,
            alignment_config,
        )

    if pause_config.max_gap_ms != alignment_config.max_observation_gap_ms:
        return unavailable("INCOMPATIBLE_OBSERVATION_GAP_POLICY")
    if binding is None or reference is None:
        return unavailable("MISSING_REFERENCE")
    if attempt is None:
        return unavailable("MISSING_ATTEMPT")
    if binding.approved is not True:
        return unavailable("REFERENCE_NOT_APPROVED")
    if (
        not isinstance(binding.reference_id, str)
        or not binding.reference_id.strip()
        or type(binding.revision) is not int
        or binding.revision < 1
    ):
        return unavailable("INVALID_REFERENCE_BINDING")
    for name, source in (("REFERENCE", reference), ("ATTEMPT", attempt)):
        if source.quality_status != "ASSESSABLE":
            return unavailable(
                name
                + ("_GATE_REJECTED" if source.quality_status == "UNASSESSABLE" else "_QUALITY_UNAVAILABLE")
            )
        if (
            source.reference_id != binding.reference_id
            or type(source.reference_revision) is not int
            or source.reference_revision != binding.revision
        ):
            return unavailable("REFERENCE_REVISION_MISMATCH")
        if source.track is None:
            return unavailable(name + "_ANGLES_UNAVAILABLE")
        if source.track.active_sides != ("LEFT", "RIGHT"):
            return unavailable("BILATERAL_INPUT_REQUIRED")
        if any(
            not isinstance(v, str) or not v.strip()
            for v in (
                source.mask_policy_version,
                source.quality_config_version,
                source.pipeline_version,
            )
        ):
            return unavailable("MISSING_PRODUCER_VERSION")
        if source.mask_basis != "RECEIVED_POSITION":
            return unavailable("UNSUPPORTED_MASK_BASIS")
        if not isinstance(source.mask_frame_ids, tuple) or not isinstance(source.received_mask, tuple):
            return unavailable("MUTABLE_MASK")
        if (
            any(type(frame_id) is not int for frame_id in source.mask_frame_ids)
            or source.mask_frame_ids != source.track.position_to_frame_id
        ):
            return unavailable("MASK_FRAME_ASSOCIATION_MISMATCH")
        if len(source.track.samples) > alignment_config.max_source_samples:
            return unavailable("SOURCE_LIMIT_EXCEEDED")
    if any(
        getattr(reference, field) != getattr(attempt, field)
        for field in (
            "mask_policy_version",
            "quality_config_version",
            "pipeline_version",
        )
    ):
        return unavailable("INCOMPATIBLE_PRODUCER_VERSION")
    if binding.excursions is None:
        return unavailable("REFERENCE_FEATURE_UNAVAILABLE")
    if (
        not isinstance(binding.excursions.excursions_deg, tuple)
        or len(binding.excursions.excursions_deg) != 2
        or any(not finite_number(v) or not 0 < v <= 180 for v in binding.excursions.excursions_deg)
    ):
        return unavailable("INVALID_REFERENCE_EXCURSION")
    try:
        require_compatible(reference.track, attempt.track)
        if any(
            getattr(reference.track, field) != getattr(binding.excursions, field)
            for field in (
                "active_sides",
                "exercise",
                "feature_version",
                "coordinate_profile",
            )
        ):
            return unavailable("INCOMPATIBLE_REFERENCE_FEATURE")
        masked_reference = replace(
            reference.track,
            samples=mask_received_samples(
                reference.track.samples,
                reference.received_mask,
                expected_channels=2,
            ),
        )
        masked_attempt = replace(
            attempt.track,
            samples=mask_received_samples(
                attempt.track.samples,
                attempt.received_mask,
                expected_channels=2,
            ),
        )
    except ReplayInputError as error:
        return unavailable(error.code)

    for name, track in (("REFERENCE", masked_reference), ("ATTEMPT", masked_attempt)):
        readiness = input_readiness(track.samples, expected_channels=2)
        if readiness.status != "AVAILABLE":
            return unavailable(name + "_" + readiness.reason_codes[0])

    pause = measure_track_holds(
        attempt.track,
        binding.excursions,
        attempt.received_mask,
        quality_status=attempt.quality_status,
        config=pause_config,
    )
    alignment = None
    alignment_reasons: tuple[str, ...] = ()
    if alignment_config.missing_policy == "reject" and any(
        sample.angles_deg is None or (i > 0 and not sample.continuous_from_previous)
        for track in (masked_reference, masked_attempt)
        for i, sample in enumerate(track.samples)
    ):
        alignment_reasons = ("MISSING_OR_DISCONTINUOUS_ALIGNMENT_INPUT",)
    else:
        try:
            alignment = align_tracks(masked_reference, masked_attempt, alignment_config)
        except ReplayInputError as error:
            alignment_reasons = (error.code,)
        except ValueError:
            alignment_reasons = ("ALIGNMENT_INPUT_UNAVAILABLE",)
    if alignment and any(
        (
            alignment.excluded_reference_ids,
            alignment.excluded_attempt_ids,
            alignment.reference_gap_before_ids,
            alignment.attempt_gap_before_ids,
        )
    ):
        alignment_reasons = ("PARTIAL_ALIGNMENT_COVERAGE",)
    if alignment and alignment.endpoint_coverage != "COMPLETE":
        alignment_reasons += ("INCOMPLETE_ALIGNMENT_ENDPOINT_COVERAGE",)
    complete = pause.status == "MEASURED" and alignment is not None and not alignment_reasons
    reasons = tuple(dict.fromkeys(pause.reason_codes + alignment_reasons))
    return CandidateReplay(
        "AVAILABLE" if complete else "PARTIAL" if pause.status == "MEASURED" or alignment else "UNAVAILABLE",
        pause,
        "PARTIAL" if alignment and alignment_reasons else "AVAILABLE" if alignment else "UNAVAILABLE",
        alignment,
        alignment_reasons,
        reasons,
        pause_config,
        alignment_config,
        reference_id=binding.reference_id,
        reference_revision=binding.revision,
        producer_versions=(
            ("pipeline", reference.pipeline_version),
            ("feature", reference.track.feature_version),
            ("coordinate_profile", reference.track.coordinate_profile),
            ("mask_policy", reference.mask_policy_version),
            ("quality_config", reference.quality_config_version),
        ),
    )
