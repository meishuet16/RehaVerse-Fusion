import type { PoseFrame } from '../../../shared/types/contracts';
import type { Frame, Sequence } from '../../../shared/services/sharedContract';

/**
 * The only landmarks the server needs for both exercises: shoulders, elbows,
 * wrists and hips (MediaPipe ids). Sending all 33 per frame would exceed the
 * request size limit for a 20 second capture, and the rest is not used.
 */
export const REQUIRED_LANDMARK_IDS = [11, 12, 13, 14, 15, 16, 23, 24] as const;

/** Mirrors the server's cap (`MAX_FRAMES`); failing here gives a clearer message than a 422. */
export const MAX_ATTEMPT_FRAMES = 1_200;

export class AttemptTooLongError extends Error {
  readonly frameCount: number;

  constructor(frameCount: number) {
    super(`Recording has ${frameCount} frames; the limit is ${MAX_ATTEMPT_FRAMES}.`);
    this.name = 'AttemptTooLongError';
    this.frameCount = frameCount;
  }
}

/** The versions an attempt must share with its reference, or the server rejects it as incompatible. */
export type SequenceVersions = Pick<Sequence, 'pipeline_version' | 'framing_revision' | 'coordinate_version'>;

const REQUIRED = new Set<number>(REQUIRED_LANDMARK_IDS);

function toFrame(frame: PoseFrame): Frame {
  // The server rejects an undetected frame that carries landmarks, so drop them here too.
  const landmarks = frame.detected
    ? frame.landmarks
        .filter((point) => REQUIRED.has(point.id))
        .map((point) => ({
          id: point.id,
          x: point.x,
          y: point.y,
          z: point.z,
          visibility: point.visibility,
          presence: point.presence ?? null,
        }))
    : [];
  return {
    frame_index: frame.frame_index,
    t_ms: frame.t_ms,
    detected: frame.detected,
    landmarks,
    capture_issue: frame.capture_issue,
  };
}

/**
 * Turns recorded camera frames into the attempt sent for analysis.
 *
 * Every frame is kept, including those where no pose was found: the quality
 * gate counts failed slots, so dropping them would hide a poor recording.
 * Frames are ordered by index and a repeated index keeps its first occurrence.
 */
export function buildAttemptSequence(frames: readonly PoseFrame[], versions: SequenceVersions): Sequence {
  const ordered = [...frames].sort((a, b) => a.frame_index - b.frame_index);
  const unique = ordered.filter((frame, i) => i === 0 || frame.frame_index !== ordered[i - 1].frame_index);
  if (unique.length > MAX_ATTEMPT_FRAMES) throw new AttemptTooLongError(unique.length);
  return {
    schema_version: '1.0',
    source: 'CAMERA',
    coordinate_space: 'WORLD_M',
    pipeline_version: versions.pipeline_version,
    framing_revision: versions.framing_revision,
    coordinate_version: versions.coordinate_version,
    frames: unique.map(toFrame),
  };
}
