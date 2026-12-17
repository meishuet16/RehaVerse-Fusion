import type { ReplayViewState } from '../components/ReplayWorkspace';
import type { DisplayFrame } from './displayFrames';
import { validateSeries } from './originalTimeline';
import { resolvePhasePath } from './phaseTimeline';
import { bindDifferences } from './suppliedDifferences';
import { suppliedPauseView } from './suppliedPause';
import { replayLimitations } from './replayReadiness';
import { validAnalysisProvenance } from './analysisProvenance';

/** Private decoded-view test contract. Not the unapproved server response schema. */
export interface SavedReplaySelection {
  sessionId: string;
  analysisId: string;
  referenceId: string;
  referenceRevision: number;
}
export interface SavedReplaySnapshot extends SavedReplaySelection {
  formatVersion: 'p4-private-saved-view-v1';
  referenceVersions: Readonly<Record<string, string>>;
  attemptVersions: Readonly<Record<string, string>>;
  view: ReplayViewState;
}
export function savedReplayKey(selection: SavedReplaySelection): string {
  return JSON.stringify([
    selection.sessionId,
    selection.analysisId,
    selection.referenceId,
    selection.referenceRevision,
  ]);
}
export function validSavedSelection(selection: SavedReplaySelection): boolean {
  return (
    !!selection &&
    [selection.sessionId, selection.analysisId, selection.referenceId].every(
      (id) => typeof id === 'string' && !!id.trim(),
    ) &&
    Number.isSafeInteger(selection.referenceRevision) &&
    selection.referenceRevision > 0
  );
}
function record(value: unknown): value is Record<string, unknown> {
  return !!value && typeof value === 'object' && !Array.isArray(value);
}

export function validSavedSnapshot(
  value: unknown,
  selected: SavedReplaySelection,
): value is SavedReplaySnapshot {
  if (
    !record(value) ||
    !validSavedSelection(selected) ||
    value.formatVersion !== 'p4-private-saved-view-v1' ||
    Object.keys(value).some(
      (key) =>
        ![
          'formatVersion',
          'sessionId',
          'analysisId',
          'referenceId',
          'referenceRevision',
          'referenceVersions',
          'attemptVersions',
          'view',
        ].includes(key),
    ) ||
    value.sessionId !== selected.sessionId ||
    value.analysisId !== selected.analysisId ||
    value.referenceId !== selected.referenceId ||
    value.referenceRevision !== selected.referenceRevision ||
    !record(value.referenceVersions) ||
    !record(value.attemptVersions)
  )
    return false;
  if (!record(value.view) || value.view.sourceKey !== savedReplayKey(selected)) return false;
  const binding = value.view.binding;
  if (value.view.analysisProvenance !== undefined && !validAnalysisProvenance(value.view.analysisProvenance))
    return false;
  if (
    binding !== undefined &&
    (!record(binding) ||
      binding.session_id !== selected.sessionId ||
      binding.analysis_id !== selected.analysisId ||
      binding.reference_id !== selected.referenceId ||
      binding.reference_revision !== selected.referenceRevision ||
      !['FORWARD_ARM_RAISE', 'SHOULDER_ABDUCTION'].includes(String(binding.exercise_id)))
  )
    return false;
  const summary = value.view.summary;
  if (
    summary !== undefined &&
    (!record(summary) ||
      !['AVAILABLE', 'PARTIAL', 'UNAVAILABLE'].includes(String(summary.alignmentStatus)) ||
      ![summary.rawCostDeg, summary.meanCostDeg].every(
        (cost) => cost === null || (typeof cost === 'number' && Number.isFinite(cost) && cost >= 0),
      ) ||
      ![
        summary.referenceObserved,
        summary.referenceReceived,
        summary.attemptObserved,
        summary.attemptReceived,
      ].every((count) => Number.isSafeInteger(count) && Number(count) >= 0) ||
      ![summary.referenceSource, summary.attemptSource, summary.featureVersion].every(
        (part) => typeof part === 'string' && part.length > 0,
      ) ||
      !(summary.projectionVersion === null || typeof summary.projectionVersion === 'string'))
  )
    return false;
  if (value.view.status === 'rejected' || value.view.status === 'unavailable')
    return (
      typeof value.view.reason === 'string' &&
      Object.keys(value.view).every((key) =>
        ['sourceKey', 'status', 'reason', 'binding', 'summary', 'analysisProvenance'].includes(key),
      )
    );
  const referenceVersions = value.referenceVersions,
    attemptVersions = value.attemptVersions;
  for (const key of ['pipeline', 'feature', 'coordinates']) {
    if (
      typeof referenceVersions[key] !== 'string' ||
      !referenceVersions[key].trim() ||
      referenceVersions[key] !== attemptVersions[key]
    )
      return false;
  }
  if (
    Object.keys(referenceVersions).some(
      (key) =>
        typeof referenceVersions[key] !== 'string' ||
        !referenceVersions[key].trim() ||
        referenceVersions[key] !== attemptVersions[key],
    ) ||
    Object.keys(referenceVersions).length !== Object.keys(attemptVersions).length
  )
    return false;
  if (!record(value.view) || value.view.sourceKey !== savedReplayKey(selected)) return false;
  const view = value.view;
  if (
    record(summary) &&
    record(view.input) &&
    ((view.input.provenance === 'APPROVED_INPUT' &&
      (summary.referenceSource !== 'APPROVED_RECORDING' || summary.attemptSource !== 'APPROVED_RECORDING')) ||
      (view.input.provenance === 'SYNTHETIC' &&
        summary.referenceSource !== 'SYNTHETIC' &&
        summary.attemptSource !== 'SYNTHETIC'))
  )
    return false;
  if (
    (view.reason !== undefined && typeof view.reason !== 'string') ||
    (view.liveModelEnabled !== undefined && typeof view.liveModelEnabled !== 'boolean') ||
    (view.liveModelApproved !== undefined && typeof view.liveModelApproved !== 'boolean')
  )
    return false;
  if (
    !['ready', 'incomplete'].includes(String(view.status)) ||
    view.gate !== 'ASSESSABLE' ||
    !record(view.input) ||
    !Array.isArray(view.evidence)
  )
    return false;
  const input = view.input;
  if (
    Object.keys(input).some(
      (key) =>
        ![
          'reference',
          'attempt',
          'edges',
          'provenance',
          'pause',
          'sourceKey',
          'maxObservationGapMs',
        ].includes(key),
    ) ||
    !Array.isArray(input.reference) ||
    !Array.isArray(input.attempt) ||
    input.reference.length === 0 ||
    input.attempt.length === 0 ||
    !Array.isArray(input.edges) ||
    !['SYNTHETIC', 'APPROVED_INPUT'].includes(String(input.provenance)) ||
    input.edges.some(
      (edge) =>
        !Array.isArray(edge) || edge.length !== 2 || edge.some((id) => !Number.isSafeInteger(id) || id < 0),
    ) ||
    (input.sourceKey !== undefined && input.sourceKey !== view.sourceKey) ||
    !record(input.pause) ||
    typeof input.pause.version !== 'string' ||
    !input.pause.version.trim() ||
    (input.maxObservationGapMs !== undefined &&
      (typeof input.maxObservationGapMs !== 'number' ||
        !Number.isFinite(input.maxObservationGapMs) ||
        input.maxObservationGapMs <= 0)) ||
    (input.pause.intervals !== undefined &&
      (!Array.isArray(input.pause.intervals) ||
        input.pause.intervals.some(
          (interval) =>
            !record(interval) ||
            typeof interval.startMs !== 'number' ||
            !Number.isFinite(interval.startMs) ||
            typeof interval.endMs !== 'number' ||
            !Number.isFinite(interval.endMs) ||
            interval.startMs < 0 ||
            interval.endMs <= interval.startMs,
        ))) ||
    !(
      input.pause.durationMs === null ||
      (typeof input.pause.durationMs === 'number' &&
        Number.isFinite(input.pause.durationMs) &&
        input.pause.durationMs >= 0)
    ) ||
    (input.pause.reason !== undefined && typeof input.pause.reason !== 'string')
  )
    return false;
  try {
    validateSeries(input.reference as DisplayFrame[]);
    validateSeries(input.attempt as DisplayFrame[]);
    if (view.analysisProvenance !== undefined) {
      const provenance = view.analysisProvenance;
      if (
        !validAnalysisProvenance(provenance) ||
        !provenance.reference.frameIds.every(
          (id, i) => (input.reference as DisplayFrame[])[i]?.frameId === id,
        ) ||
        !provenance.attempt.frameIds.every((id, i) => (input.attempt as DisplayFrame[])[i]?.frameId === id) ||
        provenance.reference.frameIds.length !== input.reference.length ||
        provenance.attempt.frameIds.length !== input.attempt.length
      )
        return false;
    }
    const typed = value as unknown as SavedReplaySnapshot;
    if (typed.view.status !== 'ready' && typed.view.status !== 'incomplete') return false;
    const pause = suppliedPauseView(typed.view.input.pause, typed.view.input.attempt.at(-1)?.tMs ?? 0);
    if (input.pause.durationMs !== null && pause.durationMs === null) return false;
    if (typed.view.status === 'ready' && replayLimitations(typed.view.input, typed.view.alignment).length)
      return false;
    if (typed.view.alignment) {
      const pairs = resolvePhasePath(
        typed.view.input.reference,
        typed.view.input.attempt,
        typed.view.alignment,
        typed.view.input.maxObservationGapMs,
      );
      if (pairs.some((pair) => pair.gapBefore) && typed.view.status !== 'incomplete') return false;
      if (typed.view.differences) bindDifferences(typed.view.differences, pairs);
    } else if (typed.view.alignment !== null || typed.view.differences?.length) return false;
    return true;
  } catch {
    return false;
  }
}
