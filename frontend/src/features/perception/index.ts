/**
 * Perception module (owner: P3 — Christ Ting Shin Ling).
 * Public surface consumed by the capture workflow. Keep MediaPipe details internal.
 */
export { CameraStage } from './CameraStage';
export { PerceptionResult } from './PerceptionResult';
export { PERCEPTION_COORDINATE_VERSION, PERCEPTION_PIPELINE_VERSION } from './MediaPipePoseAdapter';
export type { CameraStageProps, CameraTrackingState, CaptureFault } from './types';
