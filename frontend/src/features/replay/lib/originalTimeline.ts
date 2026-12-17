import { validateDisplayFrame } from './displayFrames';
import type { DisplayFrame } from './displayFrames';
import { DEFAULT_MAX_OBSERVATION_GAP_MS } from './observationPolicy';

export function validateSeries(frames: readonly DisplayFrame[]): void {
  frames.forEach((frame, i) => {
    const prev = frames[i - 1];
    if (!validateDisplayFrame(frame) || (prev && (frame.tMs <= prev.tMs || frame.frameId <= prev.frameId))) {
      throw new Error('Invalid original frame sequence');
    }
  });
}

/**
 * Call validateSeries once per immutable source before playback. tMs is elapsed
 * from capture origin: never subtract the first received timestamp or stretch.
 * Binary search uses temporal positions, never treats sparse frame IDs as offsets.
 * Between observations, both endpoints must be usable and continuous. The 250 ms
 * default is an internal display policy pending P3 approval, not interpolation.
 * At/after the final observation hold that frame if usable, otherwise stay blank.
 */
export function originalFrameAt(
  frames: readonly DisplayFrame[],
  elapsedMs: number,
  maxGapMs = DEFAULT_MAX_OBSERVATION_GAP_MS,
) {
  if (!Number.isFinite(elapsedMs) || elapsedMs < 0 || !Number.isFinite(maxGapMs) || maxGapMs <= 0) {
    throw new Error('Invalid playback time or gap limit');
  }
  if (!frames.length || elapsedMs < frames[0].tMs) return { frame: null, finished: false };
  const last = frames[frames.length - 1];
  if (elapsedMs >= last.tMs) return { frame: last.usable ? last : null, finished: true };
  let lo = 0,
    hi = frames.length - 1;
  while (lo + 1 < hi) {
    const mid = Math.floor((lo + hi) / 2);
    if (frames[mid].tMs <= elapsedMs) lo = mid;
    else hi = mid;
  }
  const a = frames[lo],
    b = frames[hi];
  if (elapsedMs === a.tMs) return { frame: a.usable ? a : null, finished: false };
  if (!a.usable || !b.usable || !b.continuousFromPrevious || b.tMs - a.tMs > maxGapMs) {
    return { frame: null, finished: false };
  }
  return { frame: elapsedMs - a.tMs <= b.tMs - elapsedMs ? a : b, finished: false };
}
