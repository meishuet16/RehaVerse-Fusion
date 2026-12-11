import { CameraOff } from 'lucide-react';
import type { ReactNode } from 'react';
import './CameraStage.css';

interface CameraStageProps {
  /** Message shown while no camera stream is active. */
  idleTitle?: string;
  idleDescription?: ReactNode;
}

/**
 * Container for the webcam preview, framing guide and tracking-quality overlay.
 *
 * Owner: P3 (perception). This Phase 0 version renders only the idle frame —
 * it never requests camera access and never draws landmarks. P3 will mount the
 * MediaPipe Tasks Vision pipeline inside this container.
 */
export function CameraStage({
  idleTitle = 'Camera preview will appear here',
  idleDescription = 'Camera access is requested only when you choose to start, and video is not stored.',
}: CameraStageProps) {
  return (
    <div className="rv-camera-stage" role="img" aria-label={idleTitle}>
      <svg className="rv-camera-stage__guide" viewBox="0 0 160 200" aria-hidden="true" fill="none">
        <circle cx="80" cy="38" r="20" />
        <path d="M44 196V120c0-30 14-50 36-50s36 20 36 50v76" />
      </svg>
      <div className="rv-camera-stage__corners" aria-hidden="true" />
      <div className="rv-camera-stage__idle">
        <span className="rv-camera-stage__icon">
          <CameraOff aria-hidden="true" />
        </span>
        <p className="rv-camera-stage__title">{idleTitle}</p>
        <p className="rv-camera-stage__text">{idleDescription}</p>
      </div>
    </div>
  );
}
