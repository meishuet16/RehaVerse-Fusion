"""Shared data contract — Pydantic models (single source of truth).

Status: DRAFT, schema_version 1.0, proposed in Shared Interface Contract v0.1.
NOT FROZEN: field names and enumerations may change at the interface freeze
(see docs/decisions/OPEN_INTERFACE_DECISIONS.md). Coordinator: P1, with every
producer/consumer. Export to JSON Schema with
``python scripts/export_contract_schemas.py`` and update the TypeScript view in
``frontend/src/shared/types/contracts.ts``.

Rules carried from the contract: finite numbers only, ``None`` for unavailable
values, relative milliseconds for sample time, UTC ISO-8601 for audit events,
no names or direct identifiers in movement records, no clinical scores.
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

SCHEMA_VERSION = "1.0"

FiniteFloat = Annotated[float, Field(allow_inf_nan=False)]
UnitInterval = Annotated[float, Field(ge=0.0, le=1.0, allow_inf_nan=False)]
NonNegInt = Annotated[int, Field(ge=0)]


class ContractModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, use_enum_values=False)


# ---------------------------------------------------------------- enumerations


class ExerciseId(StrEnum):
    FORWARD_ARM_RAISE = "FORWARD_ARM_RAISE"
    SHOULDER_ABDUCTION = "SHOULDER_ABDUCTION"


class SequenceSource(StrEnum):
    CAMERA = "CAMERA"
    SYNTHETIC = "SYNTHETIC"
    APPROVED_RECORDING = "APPROVED_RECORDING"


class ApprovalStatus(StrEnum):
    DRAFT = "DRAFT"
    APPROVED = "APPROVED"
    WITHDRAWN = "WITHDRAWN"


class SessionStatus(StrEnum):
    CREATED = "CREATED"
    CAPTURED = "CAPTURED"
    ANALYSED = "ANALYSED"
    SAVED = "SAVED"
    UNASSESSABLE = "UNASSESSABLE"
    ANALYSIS_INCOMPLETE = "ANALYSIS_INCOMPLETE"


class QualityStatus(StrEnum):
    ASSESSABLE = "ASSESSABLE"
    UNASSESSABLE = "UNASSESSABLE"


class ComponentStatus(StrEnum):
    AVAILABLE = "AVAILABLE"
    UNAVAILABLE = "UNAVAILABLE"


class PauseStatus(StrEnum):
    MEASURED = "MEASURED"
    UNAVAILABLE = "UNAVAILABLE"


class ReviewPriority(StrEnum):
    """Review priority only. LOW is not 'safe'; HIGH is not 'injury' or 'incorrect'."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class FeedbackSourceType(StrEnum):
    MEASURED = "MEASURED"
    FUZZY_RULE = "FUZZY_RULE"
    LEARNED_ESTIMATE = "LEARNED_ESTIMATE"
    HUMAN_NOTE = "HUMAN_NOTE"


class AnalysisMode(StrEnum):
    WEBCAM_ONLY = "WEBCAM_ONLY"
    FUSED = "FUSED"


class ReviewAction(StrEnum):
    NOTE = "NOTE"
    CORRECT = "CORRECT"
    DISMISS = "DISMISS"


# ---------------------------------------------------------------- pose data


class Landmark(ContractModel):
    id: NonNegInt = Field(description="Index from the agreed MediaPipe landmark map (P3 publishes).")
    x: FiniteFloat
    y: FiniteFloat
    z: FiniteFloat
    visibility: UnitInterval | None = None
    presence: UnitInterval | None = None


class PoseFrame(ContractModel):
    frame_index: NonNegInt
    t_ms: FiniteFloat = Field(ge=0, description="Milliseconds since local capture origin (not wall clock).")
    landmarks: list[Landmark]
    detected: bool
    capture_issue: str | None = None

    @model_validator(mode="after")
    def _undetected_has_no_landmarks(self) -> PoseFrame:
        if not self.detected and self.landmarks:
            raise ValueError("undetected frames must carry an empty landmark list")
        return self


class Resolution(ContractModel):
    width: Annotated[int, Field(gt=0)]
    height: Annotated[int, Field(gt=0)]


class CameraMetadata(ContractModel):
    device_pseudonym: str | None = None
    resolution: Resolution | None = None
    mirrored: bool | None = None
    requested_fps: FiniteFloat | None = None
    pipeline_version: str | None = None
    framing_protocol_revision: str | None = None


class PoseSequence(ContractModel):
    schema_version: str = SCHEMA_VERSION
    source: SequenceSource
    coordinate_space: str = Field(description="Proposed: WORLD_M (MediaPipe world landmarks, metres).")
    camera_metadata: CameraMetadata | None = None
    frames: list[PoseFrame]

    @field_validator("frames")
    @classmethod
    def _monotonic(cls, frames: list[PoseFrame]) -> list[PoseFrame]:
        for prev, cur in zip(frames, frames[1:], strict=False):
            if cur.frame_index <= prev.frame_index:
                raise ValueError("frame_index must be strictly increasing")
            if cur.t_ms < prev.t_ms:
                raise ValueError("t_ms must be monotonic non-decreasing")
        return frames


# ---------------------------------------------------------------- references & sessions


class Reference(ContractModel):
    reference_id: str
    revision: Annotated[int, Field(ge=1)]
    exercise_id: ExerciseId
    approval_status: ApprovalStatus
    approved_by: str | None = None
    approved_at: datetime | None = None
    pose_sequence: PoseSequence | None = None
    provenance: str
    quality_config_version: str | None = None


class Session(ContractModel):
    session_id: str
    trainee_id: str = Field(description="Server-derived pseudonymous identifier; never client-supplied.")
    reference_id: str
    reference_revision: Annotated[int, Field(ge=1)]
    exercise_id: ExerciseId
    status: SessionStatus
    input_source: SequenceSource
    created_at: datetime
    retention_due_at: datetime | None = None


# ---------------------------------------------------------------- analysis components


class QualityResult(ContractModel):
    status: QualityStatus
    reason_codes: list[str] = Field(default_factory=list)
    usable_count: NonNegInt
    total_count: NonNegInt
    usable_ratio: UnitInterval | None = Field(description="null when total_count is 0")
    valid_mask: list[bool]
    config_version: str


class FeatureValue(ContractModel):
    value: FiniteFloat | None
    unit: str
    start_ms: FiniteFloat | None = None
    end_ms: FiniteFloat | None = None
    uncertainty: str | None = None


class FeatureResult(ContractModel):
    range_deficit_deg: FeatureValue
    trunk_lean_deg: FeatureValue
    pause_duration_ms: FeatureValue
    reference_range_deg: FeatureValue
    observed_range_deg: FeatureValue
    extractor_version: str


class PauseResult(ContractModel):
    status: PauseStatus
    duration_ms: FiniteFloat | None = Field(
        description="null when not measurable; 0 only for an observed no-pause"
    )
    start_ms: FiniteFloat | None = None
    end_ms: FiniteFloat | None = None
    reason_codes: list[str] = Field(default_factory=list)
    algorithm_version: str


class AlignmentStep(ContractModel):
    ref_index: NonNegInt
    attempt_index: NonNegInt


class AlignmentResult(ContractModel):
    status: ComponentStatus
    path: list[AlignmentStep] = Field(default_factory=list)
    normalized_cost: FiniteFloat | None = Field(
        default=None, description="Algorithm cost, not a clinical score"
    )
    raw_cost: FiniteFloat | None = None
    algorithm_version: str
    reason_codes: list[str] = Field(default_factory=list)


class FiredRule(ContractModel):
    rule_id: str
    strength: UnitInterval
    antecedents: list[str]


class FuzzyResult(ContractModel):
    priority: ReviewPriority | None
    fired_rules: list[FiredRule] = Field(default_factory=list)
    rule_version: str
    reason_codes: list[str] = Field(default_factory=list)


class FeedbackStatement(ContractModel):
    statement_id: str
    source_type: FeedbackSourceType
    text: str
    source_refs: list[str] = Field(default_factory=list)
    uncertainty: str | None = None


class Analysis(ContractModel):
    analysis_id: str
    session_id: str
    reference_revision: Annotated[int, Field(ge=1)]
    quality: QualityResult
    features: FeatureResult | None = None
    pause: PauseResult | None = None
    alignment: AlignmentResult | None = None
    fuzzy: FuzzyResult | None = None
    statements: list[FeedbackStatement] = Field(default_factory=list)
    mode: AnalysisMode = AnalysisMode.WEBCAM_ONLY
    versions: dict[str, str] = Field(default_factory=dict)
    created_at: datetime
    learned_result: None = None


class ReviewEvent(ContractModel):
    review_id: str
    session_id: str
    analysis_id: str
    reviewer_id: str = Field(description="Server-derived from the authenticated identity.")
    action: ReviewAction
    statement_id: str | None = None
    note: str = ""
    created_at: datetime
    supersedes_review_id: str | None = None

    @model_validator(mode="after")
    def _statement_required(self) -> ReviewEvent:
        if self.action in (ReviewAction.CORRECT, ReviewAction.DISMISS) and not self.statement_id:
            raise ValueError("statement_id is required for CORRECT and DISMISS")
        return self


class BenchmarkRun(ContractModel):
    run_id: str
    task_id: str
    dataset: str
    dataset_version: str
    split_id: str
    model: str
    commit: str
    seed: int
    metrics: dict[str, FiniteFloat]
    coverage: str
    status: str
    artifact_ref: str
    limitations: list[str]


# ---------------------------------------------------------------- catalogue (infrastructure)


class ExerciseSummary(ContractModel):
    exercise_id: ExerciseId
    label: str
    summary: str


ALL_CONTRACT_MODELS: tuple[type[BaseModel], ...] = (
    Landmark,
    PoseFrame,
    CameraMetadata,
    PoseSequence,
    Reference,
    Session,
    QualityResult,
    FeatureValue,
    FeatureResult,
    PauseResult,
    AlignmentResult,
    FuzzyResult,
    FeedbackStatement,
    Analysis,
    ReviewEvent,
    BenchmarkRun,
    ExerciseSummary,
)
