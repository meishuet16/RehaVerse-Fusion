/** P4-private proposal, matching backend observation-gap-v1; uncalibrated, not C0 policy. */
export const DEFAULT_MAX_OBSERVATION_GAP_MS = 250;
export const OBSERVATION_POLICY_VERSION = 'p4-internal-observation-gap-v1';

export function requireObservationGap(maxGapMs: number): void {
  if (!Number.isFinite(maxGapMs) || maxGapMs <= 0) throw new Error('Invalid observation gap');
}
