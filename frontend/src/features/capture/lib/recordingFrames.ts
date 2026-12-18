import type { PoseFrame } from '../../../shared/types/contracts';

/** A recording stops by itself here, well inside the server's 1,200 frame cap (about 40 s at 30 fps). */
export const MAX_RECORDING_MS = 30_000;

/**
 * Starts a recording at time 0 and frame 0.
 *
 * The camera clock runs from the moment the stage started, so a recording that begins later would
 * otherwise carry a large start offset. Real timestamps are kept: every frame shifts by the same
 * amount, so gaps between frames (dropped slots) are preserved and still count against quality.
 */
export function rebaseRecording(frames: readonly PoseFrame[]): PoseFrame[] {
  if (frames.length === 0) return [];
  const { t_ms: t0, frame_index: i0 } = frames[0];
  return frames.map((frame) => ({
    ...frame,
    t_ms: frame.t_ms - t0,
    frame_index: frame.frame_index - i0,
  }));
}
