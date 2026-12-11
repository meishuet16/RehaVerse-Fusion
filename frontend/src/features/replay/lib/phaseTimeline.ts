import type { DisplayFrame } from './displayFrames';
import { validateSeries } from './originalTimeline';

export interface PhasePath {
  readonly algorithmVersion: string;
  readonly pairs: readonly (readonly [number, number])[];
}

export function resolvePhasePath(
  reference: readonly DisplayFrame[],
  attempt: readonly DisplayFrame[],
  path: PhasePath,
) {
  validateSeries(reference);
  validateSeries(attempt);
  if (path.algorithmVersion !== 'p4-internal-angle-dtw-v1' || !path.pairs.length || path.pairs.length > 600) {
    throw new Error('Alignment unavailable or incompatible internal version');
  }
  const refs = new Map(reference.map((f) => [f.frameId, f]));
  const attempts = new Map(attempt.map((f) => [f.frameId, f]));
  const first = path.pairs[0],
    last = path.pairs[path.pairs.length - 1];
  if (
    first[0] !== reference[0]?.frameId ||
    first[1] !== attempt[0]?.frameId ||
    last[0] !== reference.at(-1)?.frameId ||
    last[1] !== attempt.at(-1)?.frameId
  ) {
    throw new Error('Alignment endpoints do not match inputs');
  }
  return path.pairs.map(([refId, attemptId], index) => {
    const prev = path.pairs[index - 1];
    const ref = refs.get(refId),
      att = attempts.get(attemptId);
    if (
      !ref?.usable ||
      !att?.usable ||
      (prev && (refId < prev[0] || attemptId < prev[1] || (refId === prev[0] && attemptId === prev[1])))
    ) {
      throw new Error('Alignment contains invalid, repeated or nonmonotonic mapping');
    }
    const previousRef = prev ? refs.get(prev[0]) : null;
    const previousAttempt = prev ? attempts.get(prev[1]) : null;
    return {
      reference: ref,
      attempt: att,
      gapBefore: Boolean(
        prev &&
        ((!ref.continuousFromPrevious && prev[0] !== refId) ||
          (!att.continuousFromPrevious && prev[1] !== attemptId) ||
          (previousRef && ref.tMs - previousRef.tMs > 250) ||
          (previousAttempt && att.tMs - previousAttempt.tMs > 250)),
      ),
    };
  });
}
