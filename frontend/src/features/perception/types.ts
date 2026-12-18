import type { CameraMetadata, PoseFrame } from '../../shared/types/contracts';

export type CaptureFault = 'CAMERA_DENIED' | 'CAMERA_UNAVAILABLE' | 'MODEL_UNAVAILABLE';
export type CameraTrackingState = 'idle' | 'loading' | 'tracking' | 'error';

export interface CameraStageProps {
  /** Message shown while the camera is idle. */
  idleTitle?: string;
  idleDescription?: string;
  /** Supply P1's stream/controller to reuse the one capture stream. */
  cameraStream?: MediaStream | null;
  /** Revision of the approved capture profile selected by the session controller. */
  framingProtocolRevision?: string;
  /** P1 owns the stream. Release this stage's lease on abort, preserving other consumers. */
  requestCameraStream?: (signal: AbortSignal) => Promise<MediaStream>;
  /** Called with local pose landmarks; frames are never persisted by this component. */
  onPoseFrame?: (frame: PoseFrame) => void;
  /** Camera and model provenance for the parent PoseSequence. */
  onCameraMetadata?: (metadata: CameraMetadata) => void;
  onTrackingStateChange?: (state: CameraTrackingState, fault?: CaptureFault) => void;
}
