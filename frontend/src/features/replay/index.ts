/** Replay module (owner: P4 — Loh Su Ting): MotionMirror, original-timing and DTW-aligned replay. */
export { default } from './MotionMirrorPage';
export { MotionMirrorSessionPage } from './MotionMirrorPage';
export { motionMirrorPath, motionMirrorRoutePattern } from './lib/motionMirrorRoute';
export { MotionMirrorAction } from './components/MotionMirrorAction';
export { loadSavedSessions } from './lib/savedSessionApi';
export { adaptSharedReplay } from './lib/sharedAnalysisAdapter';
export { hasApprovedSequenceSources } from './lib/analysisProvenance';
export type { DisplayProjection } from './lib/sharedAnalysisAdapter';
export { createSharedReplayProvider } from './lib/sharedReplayProvider';
export type { SharedReplayLoaders } from './lib/sharedReplayProvider';
export { SkeletonViewport } from './components/SkeletonViewport';
export { ReplayWorkspace } from './components/ReplayWorkspace';
export type { ReplayViewState } from './components/ReplayWorkspace';
export { SavedReplayConsumer } from './components/SavedReplayConsumer';
export type { SavedReplayProvider } from './components/SavedReplayConsumer';
export type { SavedReplaySelection, SavedReplaySnapshot } from './lib/savedReplaySnapshot';
export {
  isSharedAnalysisV1,
  isSharedReviewHistoryV1,
  isSharedReviewReceiptV1,
  isSharedSessionListResponseV1,
  isSharedSessionResponseV1,
} from './lib/sharedAnalysisSchema';
export { validSavedSnapshot } from './lib/savedReplaySnapshot';
