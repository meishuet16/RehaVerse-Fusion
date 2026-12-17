/** Original shared-v1 provenance retained in the private replay view. */
export type SequenceProvenance = 'approved' | 'synthetic' | 'unverified' | 'invalid';

/** A camera source does not establish server-verified recording approval. */
export function classifySequenceProvenance(reference: unknown, attempt: unknown): SequenceProvenance {
  const sources = [reference, attempt];
  if (!sources.every((s) => s === 'APPROVED_RECORDING' || s === 'CAMERA' || s === 'SYNTHETIC'))
    return 'invalid';
  if (sources.includes('SYNTHETIC')) return 'synthetic';
  if (sources.every((s) => s === 'APPROVED_RECORDING')) return 'approved';
  return 'unverified';
}

export function hasApprovedSequenceSources(analysis: {
  reference?: { source?: unknown } | null;
  attempt?: { source?: unknown } | null;
}): boolean {
  return classifySequenceProvenance(analysis.reference?.source, analysis.attempt?.source) === 'approved';
}

export interface AnalysisProvenance {
  sourceDigest: string;
  preparedDigest: string;
  profileVersion: string;
  pipelineVersion: string;
  coordinateVersion: string;
  framingRevision: string;
  calibrationVersion: string | null;
  alignmentVersion: string;
  alignmentConfigVersion: string;
  pauseVersion: string;
  pauseConfigVersion: string;
  reference: ObservationProvenance;
  attempt: ObservationProvenance;
}
interface ObservationProvenance {
  qualityVersion: string;
  frameIds: readonly number[];
  validMask: readonly boolean[];
  gapBeforeIds: readonly number[];
  alignmentGapBeforeIds: readonly number[];
}
function record(value: unknown): value is Record<string, unknown> {
  return !!value && typeof value === 'object' && !Array.isArray(value);
}
export function validAnalysisProvenance(value: unknown): value is AnalysisProvenance {
  if (
    !record(value) ||
    ![
      value.sourceDigest,
      value.preparedDigest,
      value.profileVersion,
      value.pipelineVersion,
      value.coordinateVersion,
      value.framingRevision,
      value.alignmentVersion,
      value.alignmentConfigVersion,
      value.pauseVersion,
      value.pauseConfigVersion,
    ].every((v) => typeof v === 'string' && v.length > 0) ||
    !(
      value.calibrationVersion === null ||
      (typeof value.calibrationVersion === 'string' && value.calibrationVersion.length > 0)
    )
  )
    return false;
  return [value.reference, value.attempt].every((side) => {
    if (
      !record(side) ||
      typeof side.qualityVersion !== 'string' ||
      !side.qualityVersion ||
      !Array.isArray(side.frameIds) ||
      !Array.isArray(side.validMask) ||
      side.frameIds.length !== side.validMask.length ||
      side.frameIds.some(
        (id, i, ids) => !Number.isSafeInteger(id) || id < 0 || (i > 0 && id <= ids[i - 1]),
      ) ||
      side.validMask.some((v) => typeof v !== 'boolean')
    )
      return false;
    const noninitial = new Set(side.frameIds.slice(1));
    return [side.gapBeforeIds, side.alignmentGapBeforeIds].every(
      (gaps) =>
        Array.isArray(gaps) && new Set(gaps).size === gaps.length && gaps.every((id) => noninitial.has(id)),
    );
  });
}
