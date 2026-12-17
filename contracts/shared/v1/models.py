"""C0 review candidate. Never imported by production routes or persistence."""

from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

Id = Annotated[str, Field(min_length=1)]
Revision = Annotated[int, Field(ge=1)]
Number = Annotated[float, Field(allow_inf_nan=False)]
Nonnegative = Annotated[float, Field(ge=0, allow_inf_nan=False)]
Exercise = Literal["FORWARD_ARM_RAISE", "SHOULDER_ABDUCTION"]
Priority = Literal["LOW", "MEDIUM", "HIGH"]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)


class Binding(Record):
    session_id: Id
    analysis_id: Id
    reference_id: Id
    reference_revision: Revision
    exercise_id: Exercise


class Point(Record):
    id: Annotated[int, Field(ge=0)]
    x: Number
    y: Number
    z: Number
    visibility: Annotated[float, Field(ge=0, le=1)] | None
    presence: Annotated[float, Field(ge=0, le=1)] | None


class Frame(Record):
    frame_index: Annotated[int, Field(ge=0)]
    t_ms: Nonnegative
    detected: bool
    landmarks: list[Point]
    capture_issue: str | None

    @model_validator(mode="after")
    def valid_points(self):
        if not self.detected and self.landmarks:
            raise ValueError("undetected frame cannot contain landmarks")
        if len({p.id for p in self.landmarks}) != len(self.landmarks):
            raise ValueError("duplicate landmark ID")
        return self


class Sequence(Record):
    schema_version: Literal["1.0-candidate"]
    source: Literal["CAMERA", "SYNTHETIC", "APPROVED_RECORDING"]
    coordinate_space: Literal["WORLD_M"]
    pipeline_version: Id
    framing_revision: Id
    coordinate_version: Id
    frames: list[Frame]

    @model_validator(mode="after")
    def ordered(self):
        for a, b in zip(self.frames, self.frames[1:], strict=False):
            if b.frame_index <= a.frame_index or b.t_ms <= a.t_ms:
                raise ValueError("original IDs and timestamps must increase")
        return self


class Quality(Record):
    status: Literal["ASSESSABLE", "UNASSESSABLE"]
    received_frame_ids: list[int]
    valid_mask: list[bool]
    reason_codes: list[str]
    config_version: Id
    gap_before_ids: list[int]

    @model_validator(mode="after")
    def mask_length(self):
        if len(self.received_frame_ids) != len(self.valid_mask):
            raise ValueError("mask must index received positions")
        if any(i < 0 for i in self.received_frame_ids) or any(
            b <= a for a, b in zip(self.received_frame_ids, self.received_frame_ids[1:], strict=False)
        ):
            raise ValueError("invalid received IDs")
        if not set(self.gap_before_ids) <= set(self.received_frame_ids[1:]):
            raise ValueError("gap must precede an observed noninitial frame")
        return self


class Feature(Record):
    side: Literal["LEFT", "RIGHT"]
    reference_excursion_deg: Nonnegative | None
    attempt_excursion_deg: Nonnegative | None


class JointTriplet(Record):
    shoulder: Annotated[int, Field(ge=0)]
    elbow: Annotated[int, Field(ge=0)]
    hip: Annotated[int, Field(ge=0)]


class CalibrationProfile(Record):
    version: Id
    exercise_id: Exercise
    coordinate_version: Id
    pipeline_version: Id
    framing_revision: Id
    left: JointTriplet
    right: JointTriplet
    up_vector: tuple[Number, Number, Number] | None
    display_edges: list[tuple[int, int]]
    projection_version: str | None
    display_mirrored: bool

    @model_validator(mode="after")
    def unit_vertical(self):
        if self.up_vector is not None and abs(sum(x * x for x in self.up_vector) - 1) > 1e-6:
            raise ValueError("calibration up vector must be unit length")
        return self


class AngleRow(Record):
    frame_index: Annotated[int, Field(ge=0)]
    t_ms: Nonnegative
    left_deg: Annotated[float, Field(ge=0, le=180)] | None
    right_deg: Annotated[float, Field(ge=0, le=180)] | None
    extractor_version: Id


class PreparedInputs(Record):
    binding: Binding
    reference_angles: list[AngleRow]
    attempt_angles: list[AngleRow]
    feature_version: Id
    calibration_version: Id | None
    source_digest: Id
    prepared_digest: Id
    reason_codes: list[str]


class PauseInterval(Record):
    start_frame_id: Annotated[int, Field(ge=0)]
    end_frame_id: Annotated[int, Field(ge=0)]
    start_ms: Nonnegative
    end_ms: Nonnegative

    @model_validator(mode="after")
    def ordered(self):
        if self.end_ms < self.start_ms or self.end_frame_id < self.start_frame_id:
            raise ValueError("reversed interval")
        return self


class Pause(Record):
    status: Literal["MEASURED", "UNAVAILABLE"]
    longest_ms: Nonnegative | None
    intervals: list[PauseInterval]
    reason_codes: list[str]
    algorithm_version: Id
    config_version: Id

    @model_validator(mode="after")
    def measured_only(self):
        if self.status == "UNAVAILABLE":
            if self.longest_ms is not None or not self.reason_codes:
                raise ValueError("unavailable pause requires null duration and reasons")
        else:
            longest = max((x.end_ms - x.start_ms for x in self.intervals), default=0)
            if self.longest_ms is None or abs(self.longest_ms - longest) > 1e-6:
                raise ValueError("longest duration must match original intervals")
        return self


class Alignment(Record):
    status: Literal["AVAILABLE", "PARTIAL", "UNAVAILABLE"]
    pairs: list[tuple[int, int]]
    raw_cost_deg: Nonnegative | None
    mean_cost_deg: Nonnegative | None
    reference_gap_before_ids: list[int]
    attempt_gap_before_ids: list[int]
    algorithm_version: Id
    config_version: Id
    reason_codes: list[str]

    @model_validator(mode="after")
    def valid_path(self):
        if self.status == "UNAVAILABLE":
            if self.pairs or self.raw_cost_deg is not None or self.mean_cost_deg is not None:
                raise ValueError("unavailable alignment cannot contain a path or cost")
        elif not self.pairs or self.raw_cost_deg is None or self.mean_cost_deg is None:
            raise ValueError("available alignment requires a path and costs")
        if any(a < 0 or b < 0 for a, b in self.pairs) or any(
            c < a or d < b or (a, b) == (c, d)
            for (a, b), (c, d) in zip(self.pairs, self.pairs[1:], strict=False)
        ):
            raise ValueError("path must advance through original frame IDs")
        return self


class FiredRule(Record):
    rule_id: Id
    strength: Annotated[float, Field(ge=0, le=1)]
    version: Id


class SourceRef(Record):
    kind: Literal["feature", "rule", "model", "review"]
    id: Id
    field: str | None
    version: Id
    resolved: bool


class Statement(Record):
    statement_id: Id
    source: Literal["MEASURED", "FUZZY_RULE", "LEARNED_ESTIMATE"]
    text: str
    source_refs: list[SourceRef]
    uncertainty: str | None


class AnalysisView(Record):
    binding: Binding
    reference: Sequence
    attempt: Sequence
    reference_quality: Quality
    attempt_quality: Quality
    features: list[Feature]
    trunk_lean_abs_deg: Nonnegative | None
    trunk_lean_rel_deg: Number | None
    feature_version: Id
    calibration_version: Id | None
    pause: Pause
    alignment: Alignment
    priority: Priority | None
    fired_rules: list[FiredRule]
    statements: list[Statement]
    reason_codes: list[str]
    prepared: PreparedInputs
    profile: CalibrationProfile

    @model_validator(mode="after")
    def bind_frames(self):
        if self.prepared.binding != self.binding:
            raise ValueError("prepared binding mismatch")
        if self.profile.exercise_id != self.binding.exercise_id:
            raise ValueError("profile exercise mismatch")
        for seq, quality in ((self.reference, self.reference_quality), (self.attempt, self.attempt_quality)):
            if quality.received_frame_ids != [f.frame_index for f in seq.frames]:
                raise ValueError("quality mask not bound to original frames")
        for seq, rows in (
            (self.reference, self.prepared.reference_angles),
            (self.attempt, self.prepared.attempt_angles),
        ):
            if rows and [(r.frame_index, r.t_ms) for r in rows] != [
                (f.frame_index, f.t_ms) for f in seq.frames
            ]:
                raise ValueError("angle rows not bound to original frames")
        ref_ids = set(self.reference_quality.received_frame_ids)
        att_ids = set(self.attempt_quality.received_frame_ids)
        if any(a not in ref_ids or b not in att_ids for a, b in self.alignment.pairs):
            raise ValueError("alignment refers to unknown frame")
        if self.pause.status == "UNAVAILABLE" and self.priority is not None:
            raise ValueError("priority requires measured pause")
        if "UNASSESSABLE" in (self.reference_quality.status, self.attempt_quality.status) and (
            self.priority is not None or self.alignment.status != "UNAVAILABLE"
        ):
            raise ValueError("rejected quality cannot produce priority or alignment")
        return self


class SessionView(Record):
    binding: Binding
    status: Literal["ANALYSED", "SAVED", "UNASSESSABLE", "ANALYSIS_INCOMPLETE"]
    created_at: AwareDatetime


class SessionCreate(Record):
    reference_id: Id
    reference_revision: Revision
    exercise_id: Exercise
    idempotency_key: Annotated[str, Field(min_length=1, max_length=128)]


class SessionCreated(Record):
    session_id: Id
    reference_id: Id
    reference_revision: Revision
    exercise_id: Exercise
    status: Literal["CREATED"]
    created_at: AwareDatetime


class SessionCreatedResponse(Record):
    data: SessionCreated
    request_id: str | None


class SessionListResponse(Record):
    data: list[SessionView]
    request_id: str | None


class ReferenceView(Record):
    reference_id: Id
    revision: Revision
    exercise_id: Exercise
    approval_status: Literal["DRAFT", "APPROVED", "WITHDRAWN"]
    sequence: Sequence | None
    provenance: Id


class AnalysisSubmission(Record):
    reference_id: Id
    reference_revision: Revision
    exercise_id: Exercise
    attempt: Sequence
    idempotency_key: Annotated[str, Field(min_length=1, max_length=128)]


class SessionResponse(Record):
    data: SessionView
    request_id: str | None


class ReferenceResponse(Record):
    data: ReferenceView
    request_id: str | None


class DeletionReceipt(Record):
    session_id: Id
    deleted: Literal[True]


class DeletionResponse(Record):
    data: DeletionReceipt
    request_id: str | None


class ReviewRequest(Record):
    action: Literal["NOTE", "CORRECT", "DISMISS"]
    statement_id: Id | None
    text: Annotated[str, Field(max_length=2000)]
    reason: Annotated[str, Field(max_length=1000)]
    analysis_id: Id
    reference_revision: Revision
    expected_revision: Annotated[int, Field(ge=0)]
    idempotency_key: Annotated[str, Field(min_length=1, max_length=128)]
    supersedes_id: Id | None

    @model_validator(mode="after")
    def action_fields(self):
        if self.action != "NOTE" and (not self.statement_id or not self.reason.strip()):
            raise ValueError("correction and dismissal require statement and reason")
        if self.action != "DISMISS" and not self.text.strip():
            raise ValueError("note and correction require text")
        if self.action == "NOTE" and (self.statement_id or self.supersedes_id):
            raise ValueError("general note cannot target or supersede a statement")
        return self


class ReviewReceipt(Record):
    event_id: Id
    binding: Binding
    revision: Revision
    created_at: AwareDatetime
    action: Literal["NOTE", "CORRECT", "DISMISS"]
    statement_id: Id | None
    text: str
    reason: str
    reviewer_pseudonym: str | None
    supersedes_id: Id | None


class ReviewHistory(Record):
    binding: Binding
    revision: Annotated[int, Field(ge=0)]
    original_statements: list[Statement]
    events: list[ReviewReceipt]


class ErrorDetail(Record):
    code: Literal[
        "BAD_REQUEST",
        "UNAUTHENTICATED",
        "FORBIDDEN",
        "NOT_FOUND",
        "CONFLICT",
        "INVALID_DATA",
        "SERVICE_UNAVAILABLE",
    ]
    message: str


class ErrorEnvelope(Record):
    error: ErrorDetail
    request_id: str | None


class ReplayResponse(Record):
    data: AnalysisView
    request_id: str | None


class ReviewResponse(Record):
    data: ReviewReceipt
    request_id: str | None


class HistoryResponse(Record):
    data: ReviewHistory
    request_id: str | None


class CandidateSchemas(Record):
    replay: ReplayResponse
    review_request: ReviewRequest
    review_response: ReviewResponse
    history: HistoryResponse
    error: ErrorEnvelope
    session: SessionResponse
    sessions: SessionListResponse
    reference: ReferenceResponse
    submission: AnalysisSubmission
    deletion: DeletionResponse
    session_create: SessionCreate
    session_created: SessionCreatedResponse
