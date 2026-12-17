import type { ResolvedPhasePair } from './phaseTimeline';

/** P4-private DTW-paired presentation values from a producer; not geometry.
 * referenceMs and attemptMs are independent original times. Plotting against
 * attemptMs does not turn these pairs into same-time/unwarped differences.
 * Producer approval is external; this type alone does not establish it.
 */
export interface SuppliedDifference {
  readonly referenceId: number;
  readonly attemptId: number;
  readonly referenceMs: number;
  readonly attemptMs: number;
  readonly signedDegrees: number | null;
  readonly rightSignedDegrees?: number | null;
  readonly gapBefore?: boolean;
}

export function validDifference(row: SuppliedDifference): boolean {
  return (
    Number.isSafeInteger(row.referenceId) &&
    row.referenceId >= 0 &&
    Number.isSafeInteger(row.attemptId) &&
    row.attemptId >= 0 &&
    Number.isFinite(row.referenceMs) &&
    row.referenceMs >= 0 &&
    Number.isFinite(row.attemptMs) &&
    row.attemptMs >= 0 &&
    (row.signedDegrees === null || Number.isFinite(row.signedDegrees)) &&
    (row.rightSignedDegrees === undefined ||
      row.rightSignedDegrees === null ||
      Number.isFinite(row.rightSignedDegrees))
  );
}

/** Bind each supplied value to the exact resolved original samples; never recompute angles. */
export function bindDifferences(rows: readonly SuppliedDifference[], pairs: readonly ResolvedPhasePair[]) {
  if (!rows.length || rows.length !== pairs.length) throw new Error('Difference mapping unavailable');
  return rows.map((row, i) => {
    const pair = pairs[i];
    if (
      !validDifference(row) ||
      row.referenceId !== pair.reference.frameId ||
      row.attemptId !== pair.attempt.frameId ||
      Math.abs(row.referenceMs - pair.reference.tMs) > 1e-6 ||
      Math.abs(row.attemptMs - pair.attempt.tMs) > 1e-6
    ) {
      throw new Error('Difference mapping does not match original samples');
    }
    return { ...row, gapBefore: Boolean(row.gapBefore || pair.gapBefore) };
  });
}
