/**
 * Shared data contract — TypeScript view.
 *
 * Status: DRAFT (schema_version 1.0, proposed in Shared Interface Contract v0.1).
 * Source of truth: backend Pydantic models in `backend/app/contracts/`, exported
 * to JSON Schema under `contracts/jsonschema/v1/`. Keep this file in step with
 * those schemas; `tests/contracts.test.ts` checks the enumerations against them.
 *
 * Do not rename fields without recording the change in
 * docs/decisions/OPEN_INTERFACE_DECISIONS.md and getting affected owners' approval.
 */

export const SCHEMA_VERSION = '1.0';

export const EXERCISE_IDS = ['FORWARD_ARM_RAISE', 'SHOULDER_ABDUCTION'] as const;
export type ExerciseId = (typeof EXERCISE_IDS)[number];

export type SequenceSource = 'CAMERA' | 'SYNTHETIC' | 'APPROVED_RECORDING';
export type ApprovalStatus = 'DRAFT' | 'APPROVED' | 'WITHDRAWN';
export type SessionStatus =
  'CREATED' | 'CAPTURED' | 'ANALYSED' | 'SAVED' | 'UNASSESSABLE' | 'ANALYSIS_INCOMPLETE';
export type QualityStatus = 'ASSESSABLE' | 'UNASSESSABLE';
export type ComponentStatus = 'AVAILABLE' | 'UNAVAILABLE';
export type PauseStatus = 'MEASURED' | 'UNAVAILABLE';
export type ReviewPriority = 'LOW' | 'MEDIUM' | 'HIGH';
export type FeedbackSourceType = 'MEASURED' | 'FUZZY_RULE' | 'LEARNED_ESTIMATE' | 'HUMAN_NOTE';
export type AnalysisMode = 'WEBCAM_ONLY' | 'FUSED';
export type ReviewAction = 'NOTE' | 'CORRECT' | 'DISMISS';

/** Timestamps inside sequences are relative milliseconds; audit timestamps are UTC ISO-8601. */
export type IsoDateTime = string;

export interface Landmark {
  id: number;
  x: number;
  y: number;
  z: number;
  visibility: number | null;
  presence?: number | null;
}

export interface PoseFrame {
  frame_index: number;
  t_ms: number;
  landmarks: Landmark[];
  detected: boolean;
  capture_issue: string | null;
}

export interface CameraMetadata {
  device_pseudonym: string | null;
  resolution: { width: number; height: number } | null;
  mirrored: boolean | null;
  requested_fps: number | null;
  pipeline_version: string | null;
  framing_protocol_revision: string | null;
}

export interface PoseSequence {
  schema_version: string;
  source: SequenceSource;
  coordinate_space: string;
  camera_metadata: CameraMetadata | null;
  frames: PoseFrame[];
}

export interface Reference {
  reference_id: string;
  revision: number;
  exercise_id: ExerciseId;
  approval_status: ApprovalStatus;
  approved_by: string | null;
  approved_at: IsoDateTime | null;
  pose_sequence: PoseSequence | null;
  provenance: string;
  quality_config_version: string | null;
}

export interface Session {
  session_id: string;
  trainee_id: string;
  reference_id: string;
  reference_revision: number;
  exercise_id: ExerciseId;
  status: SessionStatus;
  input_source: SequenceSource;
  created_at: IsoDateTime;
  retention_due_at: IsoDateTime | null;
}

export interface QualityResult {
  status: QualityStatus;
  reason_codes: string[];
  usable_count: number;
  total_count: number;
  usable_ratio: number | null;
  valid_mask: boolean[];
  config_version: string;
}

export interface FeatureValue {
  value: number | null;
  unit: string;
  start_ms: number | null;
  end_ms: number | null;
  uncertainty: string | null;
}

export interface FeatureResult {
  range_deficit_deg: FeatureValue;
  trunk_lean_deg: FeatureValue;
  pause_duration_ms: FeatureValue;
  reference_range_deg: FeatureValue;
  observed_range_deg: FeatureValue;
  extractor_version: string;
}

export interface PauseResult {
  status: PauseStatus;
  duration_ms: number | null;
  start_ms: number | null;
  end_ms: number | null;
  reason_codes: string[];
  algorithm_version: string;
}

export interface AlignmentStep {
  ref_index: number;
  attempt_index: number;
}

export interface AlignmentResult {
  status: ComponentStatus;
  path: AlignmentStep[];
  normalized_cost: number | null;
  raw_cost: number | null;
  algorithm_version: string;
  reason_codes: string[];
}

export interface FiredRule {
  rule_id: string;
  strength: number;
  antecedents: string[];
}

export interface FuzzyResult {
  priority: ReviewPriority | null;
  fired_rules: FiredRule[];
  rule_version: string;
  reason_codes: string[];
}

export interface FeedbackStatement {
  statement_id: string;
  source_type: FeedbackSourceType;
  text: string;
  source_refs: string[];
  uncertainty: string | null;
}

export interface Analysis {
  analysis_id: string;
  session_id: string;
  reference_revision: number;
  quality: QualityResult;
  features: FeatureResult | null;
  pause: PauseResult | null;
  alignment: AlignmentResult | null;
  fuzzy: FuzzyResult | null;
  statements: FeedbackStatement[];
  mode: AnalysisMode;
  versions: Record<string, string>;
  created_at: IsoDateTime;
  learned_result: null;
}

export interface ReviewEvent {
  review_id: string;
  session_id: string;
  analysis_id: string;
  reviewer_id: string;
  action: ReviewAction;
  statement_id: string | null;
  note: string;
  created_at: IsoDateTime;
  supersedes_review_id: string | null;
}

export interface BenchmarkRun {
  run_id: string;
  task_id: string;
  dataset: string;
  dataset_version: string;
  split_id: string;
  model: string;
  commit: string;
  seed: number;
  metrics: Record<string, number>;
  coverage: string;
  status: string;
  artifact_ref: string;
  limitations: string[];
}

/** Infrastructure-level exercise catalogue entry served by GET /api/v1/exercises. */
export interface ExerciseSummary {
  exercise_id: ExerciseId;
  label: string;
  summary: string;
}
