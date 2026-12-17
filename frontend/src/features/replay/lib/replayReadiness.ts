import type { OriginalReplayProps } from '../components/OriginalReplayPlayer';
import type { PhasePath } from './phaseTimeline';
import { resolvePhasePath } from './phaseTimeline';
import { suppliedPauseView } from './suppliedPause';

/** Private presentation completeness, not a gate, wire schema or approval policy.
 * Differences/evidence may be absent and must remain explicitly unavailable.
 */
export function replayLimitations(input: OriginalReplayProps, alignment: PhasePath | null): string[] {
  const reasons: string[] = [];
  if (input.reference.length < 2 || input.attempt.length < 2)
    reasons.push('Insufficient original observations for complete replay.');
  const pause = suppliedPauseView(input.pause, input.attempt.at(-1)?.tMs ?? 0);
  if (pause.durationMs === null) reasons.push('Original-time pause is unavailable.');
  else if (pause.durationMs > 0 && !pause.intervals.length)
    reasons.push('Original-time pause interval markers are unavailable.');
  if (!alignment) reasons.push('Alignment is unavailable.');
  else {
    if (alignment.coverage === 'PARTIAL') reasons.push('Alignment has partial observation coverage.');
    try {
      const pairs = resolvePhasePath(input.reference, input.attempt, alignment, input.maxObservationGapMs);
      if (pairs.some((pair) => pair.gapBefore)) reasons.push('Original observation coverage is incomplete.');
    } catch {
      reasons.push('Alignment does not cover valid original endpoints and observations.');
    }
  }
  return reasons;
}
