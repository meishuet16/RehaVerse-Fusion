import type {
  AnalysisView,
  Binding,
  CalibrationProfile,
  Frame,
  Sequence,
} from '../../../../../contracts/shared/v1/shared';
import type { ReplayViewState } from '../components/ReplayWorkspace';
import type { EvidenceEntry } from '../components/EvidencePanel';
import type { DisplayPoint } from './displayFrames';
import type { SuppliedDifference } from './suppliedDifferences';
import type { SavedReplaySnapshot } from './savedReplaySnapshot';
import { savedReplayKey } from './savedReplaySnapshot';
import { isSharedAnalysisV1, isSharedReviewHistoryV1 } from './sharedAnalysisSchema';
import { ReplayLoadFailure } from './latestReplayRequest';
import { replayLimitations } from './replayReadiness';
import { resolvePhasePath } from './phaseTimeline';
import { classifySequenceProvenance } from './analysisProvenance';

/** Inject only an approved, versioned projection. Coordinates returned here
 * are display coordinates. No world-to-screen transform is defined by P4.
 */
export interface DisplayProjection {
  readonly version: string;
  project(frame: Frame, profile: CalibrationProfile): readonly DisplayPoint[];
}

function sameBinding(a: Binding, b: Binding): boolean {
  return (
    a.session_id === b.session_id &&
    a.analysis_id === b.analysis_id &&
    a.reference_id === b.reference_id &&
    a.reference_revision === b.reference_revision &&
    a.exercise_id === b.exercise_id
  );
}

function validateSource(analysis: AnalysisView, expected: Binding): void {
  const { binding, prepared, profile, reference, attempt, alignment, pause } = analysis;
  if (
    !sameBinding(binding, expected) ||
    !sameBinding(binding, prepared.binding) ||
    binding.exercise_id !== profile.exercise_id ||
    !Number.isSafeInteger(binding.reference_revision) ||
    prepared.feature_version !== analysis.feature_version ||
    prepared.calibration_version !== analysis.calibration_version ||
    profile.left.shoulder !== 11 ||
    profile.left.elbow !== 13 ||
    profile.left.hip !== 23 ||
    profile.right.shoulder !== 12 ||
    profile.right.elbow !== 14 ||
    profile.right.hip !== 24 ||
    new Set(analysis.features.map((feature) => feature.side)).size !== analysis.features.length ||
    new Set(analysis.statements.map((statement) => statement.statement_id)).size !==
      analysis.statements.length ||
    new Set(analysis.fired_rules.map((rule) => rule.version + ':' + rule.rule_id)).size !==
      analysis.fired_rules.length
  )
    throw new ReplayLoadFailure('malformed');

  for (const [sequence, quality, angles, gaps] of [
    [reference, analysis.reference_quality, prepared.reference_angles, alignment.reference_gap_before_ids],
    [attempt, analysis.attempt_quality, prepared.attempt_angles, alignment.attempt_gap_before_ids],
  ] as const) {
    if (
      sequence.pipeline_version !== profile.pipeline_version ||
      sequence.coordinate_version !== profile.coordinate_version ||
      sequence.framing_revision !== profile.framing_revision ||
      sequence.frames.length > 10000 ||
      quality.received_frame_ids.length !== sequence.frames.length ||
      quality.valid_mask.length !== sequence.frames.length ||
      (angles.length !== 0 && angles.length !== sequence.frames.length)
    )
      throw new ReplayLoadFailure('malformed');
    const ids = new Set<number>();
    sequence.frames.forEach((frame, i) => {
      const previous = sequence.frames[i - 1];
      if (
        !Number.isSafeInteger(frame.frame_index) ||
        !Number.isFinite(frame.t_ms) ||
        (previous && (frame.frame_index <= previous.frame_index || frame.t_ms <= previous.t_ms)) ||
        quality.received_frame_ids[i] !== frame.frame_index ||
        (quality.valid_mask[i] && !frame.detected) ||
        (!frame.detected && frame.landmarks.length > 0) ||
        new Set(frame.landmarks.map((point) => point.id)).size !== frame.landmarks.length ||
        frame.landmarks.some((point) => !Number.isSafeInteger(point.id) || point.id > 32) ||
        (angles.length > 0 && (angles[i].frame_index !== frame.frame_index || angles[i].t_ms !== frame.t_ms))
      )
        throw new ReplayLoadFailure('malformed');
      ids.add(frame.frame_index);
    });
    const noninitial = new Set(sequence.frames.slice(1).map((frame) => frame.frame_index));
    for (const list of [quality.gap_before_ids, gaps]) {
      if (new Set(list).size !== list.length || list.some((id) => !noninitial.has(id)))
        throw new ReplayLoadFailure('malformed');
    }
  }
  const refUsable = new Set(
    analysis.reference_quality.received_frame_ids.filter((_, i) => analysis.reference_quality.valid_mask[i]),
  );
  const attUsable = new Set(
    analysis.attempt_quality.received_frame_ids.filter((_, i) => analysis.attempt_quality.valid_mask[i]),
  );
  if (
    alignment.pairs.some(
      ([r, a], i) =>
        !refUsable.has(r) ||
        !attUsable.has(a) ||
        (i > 0 &&
          (r < alignment.pairs[i - 1][0] ||
            a < alignment.pairs[i - 1][1] ||
            (r === alignment.pairs[i - 1][0] && a === alignment.pairs[i - 1][1]))),
    )
  )
    throw new ReplayLoadFailure('malformed');
  if (
    (alignment.status === 'UNAVAILABLE' &&
      (alignment.pairs.length || alignment.raw_cost_deg !== null || alignment.mean_cost_deg !== null)) ||
    (alignment.status !== 'UNAVAILABLE' &&
      (!alignment.pairs.length || alignment.raw_cost_deg === null || alignment.mean_cost_deg === null)) ||
    (pause.status === 'UNAVAILABLE' &&
      (pause.longest_ms !== null || pause.intervals.length || !pause.reason_codes.length)) ||
    (pause.status === 'MEASURED' &&
      (pause.longest_ms === null ||
        Math.abs(pause.longest_ms - Math.max(0, ...pause.intervals.map((p) => p.end_ms - p.start_ms))) >
          1e-6))
  )
    throw new ReplayLoadFailure('malformed');
  let end = -1;
  const attemptFrames = new Map(attempt.frames.map((frame) => [frame.frame_index, frame]));
  for (const interval of pause.intervals) {
    if (
      interval.start_ms < end ||
      interval.end_ms < interval.start_ms ||
      interval.end_frame_id < interval.start_frame_id ||
      attemptFrames.get(interval.start_frame_id)?.t_ms !== interval.start_ms ||
      attemptFrames.get(interval.end_frame_id)?.t_ms !== interval.end_ms
    )
      throw new ReplayLoadFailure('malformed');
    end = interval.end_ms;
  }
  if (
    (analysis.reference_quality.status === 'UNASSESSABLE' ||
      analysis.attempt_quality.status === 'UNASSESSABLE') &&
    (analysis.priority !== null || alignment.status !== 'UNAVAILABLE')
  )
    throw new ReplayLoadFailure('malformed');
  if (pause.status === 'UNAVAILABLE' && analysis.priority !== null) throw new ReplayLoadFailure('malformed');
}

function projectedFrames(
  sequence: Sequence,
  quality: AnalysisView['reference_quality'],
  gaps: readonly number[],
  profile: CalibrationProfile,
  projection: DisplayProjection,
) {
  const before = new Set([...quality.gap_before_ids, ...gaps]);
  return sequence.frames.map((frame, i) => {
    const usable = frame.detected && quality.valid_mask[i];
    const points = usable ? projection.project(frame, profile) : [];
    const ids = new Set(frame.landmarks.map((point) => point.id));
    if (
      !Array.isArray(points) ||
      new Set(points.map((point) => point.id)).size !== points.length ||
      points.some(
        (point) =>
          !ids.has(point.id) ||
          typeof point.usable !== 'boolean' ||
          !Number.isFinite(point.x) ||
          !Number.isFinite(point.y) ||
          point.x < 0 ||
          point.x > 100 ||
          point.y < 0 ||
          point.y > 100,
      )
    )
      throw new ReplayLoadFailure('malformed');
    return {
      frameId: frame.frame_index,
      tMs: frame.t_ms,
      points: points.map((point) => ({ ...point })),
      usable: usable && points.some((point) => point.usable),
      continuousFromPrevious: i > 0 && !before.has(frame.frame_index),
    };
  });
}

function evidenceFor(analysis: AnalysisView): EvidenceEntry[] {
  const entries: EvidenceEntry[] = [];
  const deficits = analysis.features.map((feature) =>
    feature.reference_excursion_deg === null || feature.attempt_excursion_deg === null
      ? null
      : Math.max(0, feature.reference_excursion_deg - feature.attempt_excursion_deg),
  );
  const range =
    analysis.features.length === 2 &&
    new Set(analysis.features.map((f) => f.side)).size === 2 &&
    deficits.every((v) => v !== null)
      ? Math.max(...(deficits as number[]))
      : null;
  const measured = (
    kind: NonNullable<EvidenceEntry['measurement']>['kind'],
    value: number | null,
    version: string,
    unit: 'deg' | 'ms' = 'deg',
  ) =>
    entries.push({
      id: kind,
      source: 'MEASURED',
      label: kind,
      text: null,
      version,
      uncertainty: 'Estimated from supplied observations.',
      unavailableReason: value === null ? 'Not supplied or unavailable' : undefined,
      measurement: { kind, value, unit },
      refs: [{ label: kind, resolved: value !== null }],
    });
  measured('range_deficit', range, analysis.feature_version);
  measured('trunk_lean_absolute', analysis.trunk_lean_abs_deg, analysis.feature_version);
  measured('trunk_lean_reference_difference', analysis.trunk_lean_rel_deg, analysis.feature_version);
  measured('pause_duration', analysis.pause.longest_ms, analysis.pause.algorithm_version, 'ms');
  for (const feature of analysis.features) {
    for (const [label, value] of [
      ['reference excursion', feature.reference_excursion_deg],
      ['attempt excursion', feature.attempt_excursion_deg],
    ] as const)
      entries.push({
        id: feature.side + '-' + label,
        source: 'MEASURED',
        label: feature.side + ' ' + label,
        text: value === null ? 'Unavailable' : value + ' deg',
        version: analysis.feature_version,
        uncertainty: 'Estimated from supplied observations.',
        refs: [],
      });
  }
  const versions = [...new Set(analysis.fired_rules.map((rule) => rule.version))];
  if (!versions.length) versions.push('unavailable');
  for (const version of versions)
    entries.push({
      id: 'fuzzy-' + version,
      source: 'FUZZY_RULE',
      label: 'Review priority',
      text: null,
      version,
      uncertainty: 'Priority supports human review.',
      refs: [],
      unavailableReason: analysis.reason_codes.join(', '),
      fuzzy: {
        priority: analysis.priority,
        configVersion: version,
        rules: analysis.fired_rules
          .filter((rule) => rule.version === version)
          .map((rule) => ({ id: rule.rule_id, strength: rule.strength, antecedents: [] })),
      },
    });
  for (const statement of analysis.statements)
    entries.push({
      id: 'statement-' + statement.statement_id,
      source: statement.source,
      label: statement.statement_id,
      text: statement.text,
      version: [...new Set(statement.source_refs.map((ref) => ref.version))].join(', ') || 'unavailable',
      uncertainty: statement.uncertainty ?? 'Uncertainty not supplied.',
      refs: statement.source_refs.map((ref) => ({
        label: ref.kind + ': ' + ref.id + (ref.field ? ' · ' + ref.field : ''),
        resolved: ref.resolved,
        target: { kind: ref.kind, id: ref.id, field: ref.field, version: ref.version },
      })),
    });
  return entries;
}

/** Only call with history already authorised by the server for this viewer. */
function reviewEvidence(response: unknown, analysis: AnalysisView): EvidenceEntry[] {
  if (response === undefined) return [];
  if (
    !response ||
    typeof response !== 'object' ||
    Array.isArray(response) ||
    Object.keys(response).some((key) => key !== 'data' && key !== 'request_id') ||
    !('data' in response) ||
    !('request_id' in response) ||
    !(response.request_id === null || typeof response.request_id === 'string') ||
    !isSharedReviewHistoryV1(response.data)
  )
    throw new ReplayLoadFailure('malformed');
  const history = response.data;
  const statementKey = (s: AnalysisView['statements'][number]) =>
    JSON.stringify([
      s.statement_id,
      s.source,
      s.text,
      s.uncertainty,
      s.source_refs.map((r) => [r.kind, r.id, r.field, r.version, r.resolved]),
    ]);
  if (
    !sameBinding(history.binding, analysis.binding) ||
    history.original_statements.length !== analysis.statements.length ||
    history.original_statements.some((s, i) => statementKey(s) !== statementKey(analysis.statements[i]))
  )
    throw new ReplayLoadFailure('malformed');
  const statementIds = new Set(analysis.statements.map((s) => s.statement_id));
  const eventIds = new Set<string>();
  let previousRevision = 0;
  return history.events.map((event) => {
    if (
      !sameBinding(event.binding, analysis.binding) ||
      eventIds.has(event.event_id) ||
      event.revision <= previousRevision ||
      event.revision > history.revision ||
      (event.statement_id !== null && !statementIds.has(event.statement_id)) ||
      (event.supersedes_id !== null && !eventIds.has(event.supersedes_id)) ||
      !/T.*(Z|[+-]\d\d:\d\d)$/.test(event.created_at) ||
      !Number.isFinite(Date.parse(event.created_at))
    )
      throw new ReplayLoadFailure('malformed');
    eventIds.add(event.event_id);
    previousRevision = event.revision;
    return {
      id: 'review-' + event.event_id,
      source: 'HUMAN_NOTE',
      label: 'Human review: ' + event.action,
      text: event.text || event.reason,
      version: 'Review revision ' + event.revision,
      uncertainty: 'Reason: ' + (event.reason || 'Not supplied') + ' · ' + event.created_at,
      refs: event.statement_id
        ? [{ label: 'Original statement: ' + event.statement_id, resolved: true }]
        : [],
    };
  });
}

/** Convert a server-validated shared v1 response using the independently
 * resolved authorised binding. This function never fetches or authorises.
 */
export function adaptSharedReplay(
  response: unknown,
  expected: Binding,
  projection?: DisplayProjection,
  authorizedReviewResponse?: unknown,
): SavedReplaySnapshot {
  if (
    !response ||
    typeof response !== 'object' ||
    Array.isArray(response) ||
    Object.keys(response).some((key) => key !== 'data' && key !== 'request_id') ||
    !('data' in response) ||
    !('request_id' in response) ||
    !(response.request_id === null || typeof response.request_id === 'string') ||
    !isSharedAnalysisV1(response.data)
  )
    throw new ReplayLoadFailure('malformed');
  const analysis = response.data;
  validateSource(analysis, expected);
  const selection = {
    sessionId: expected.session_id,
    analysisId: expected.analysis_id,
    referenceId: expected.reference_id,
    referenceRevision: expected.reference_revision,
  };
  const sourceKey = savedReplayKey(selection);
  const versions = {
    pipeline: analysis.profile.pipeline_version,
    feature: analysis.feature_version,
    coordinates: analysis.profile.coordinate_version,
    framing: analysis.profile.framing_revision,
  };
  const snapshot = (view: ReplayViewState): SavedReplaySnapshot => ({
    ...selection,
    formatVersion: 'p4-private-saved-view-v1',
    referenceVersions: { ...versions },
    attemptVersions: { ...versions },
    view,
  });
  const summary = {
    alignmentStatus: analysis.alignment.status,
    rawCostDeg: analysis.alignment.raw_cost_deg,
    meanCostDeg: analysis.alignment.mean_cost_deg,
    referenceObserved: analysis.reference_quality.valid_mask.filter(Boolean).length,
    referenceReceived: analysis.reference.frames.length,
    attemptObserved: analysis.attempt_quality.valid_mask.filter(Boolean).length,
    attemptReceived: analysis.attempt.frames.length,
    referenceSource: analysis.reference.source,
    attemptSource: analysis.attempt.source,
    projectionVersion: analysis.profile.projection_version,
    featureVersion: analysis.feature_version,
  };
  const observation = (quality: AnalysisView['reference_quality'], alignmentGaps: number[]) => ({
    qualityVersion: quality.config_version,
    frameIds: [...quality.received_frame_ids],
    validMask: [...quality.valid_mask],
    gapBeforeIds: [...quality.gap_before_ids],
    alignmentGapBeforeIds: [...alignmentGaps],
  });
  const analysisProvenance = {
    sourceDigest: analysis.prepared.source_digest,
    preparedDigest: analysis.prepared.prepared_digest,
    profileVersion: analysis.profile.version,
    pipelineVersion: analysis.profile.pipeline_version,
    coordinateVersion: analysis.profile.coordinate_version,
    framingRevision: analysis.profile.framing_revision,
    calibrationVersion: analysis.calibration_version,
    alignmentVersion: analysis.alignment.algorithm_version,
    alignmentConfigVersion: analysis.alignment.config_version,
    pauseVersion: analysis.pause.algorithm_version,
    pauseConfigVersion: analysis.pause.config_version,
    reference: observation(analysis.reference_quality, analysis.alignment.reference_gap_before_ids),
    attempt: observation(analysis.attempt_quality, analysis.alignment.attempt_gap_before_ids),
  };
  if (classifySequenceProvenance(analysis.reference.source, analysis.attempt.source) !== 'approved') {
    return snapshot({
      sourceKey,
      binding: analysis.binding,
      analysisProvenance,
      status: 'unavailable',
      reason:
        'Saved replay requires approved recordings. Sources: ' +
        analysis.reference.source +
        ' / ' +
        analysis.attempt.source +
        '.',
    });
  }
  const humanEvidence = reviewEvidence(authorizedReviewResponse, analysis);
  const base = { sourceKey, binding: analysis.binding, summary, analysisProvenance };
  if (
    analysis.reference_quality.status === 'UNASSESSABLE' ||
    analysis.attempt_quality.status === 'UNASSESSABLE'
  )
    return snapshot({
      ...base,
      status: 'rejected',
      reason:
        [...analysis.reference_quality.reason_codes, ...analysis.attempt_quality.reason_codes].join(', ') ||
        'Quality gate rejected the input.',
    });
  const { profile } = analysis;
  if (
    !projection ||
    !profile.projection_version ||
    projection.version !== profile.projection_version ||
    !profile.display_edges.length
  )
    return snapshot({
      ...base,
      status: 'unavailable',
      reason: 'Approved display projection unavailable or incompatible.',
    });
  const edgeKeys = new Set<string>();
  for (const [a, b] of profile.display_edges) {
    const key = [Math.min(a, b), Math.max(a, b)].join(':');
    if (
      !Number.isSafeInteger(a) ||
      !Number.isSafeInteger(b) ||
      a < 0 ||
      b < 0 ||
      a > 32 ||
      b > 32 ||
      a === b ||
      edgeKeys.has(key)
    )
      throw new ReplayLoadFailure('malformed');
    edgeKeys.add(key);
  }
  const reference = projectedFrames(
    analysis.reference,
    analysis.reference_quality,
    analysis.alignment.reference_gap_before_ids,
    profile,
    projection,
  );
  const attempt = projectedFrames(
    analysis.attempt,
    analysis.attempt_quality,
    analysis.alignment.attempt_gap_before_ids,
    profile,
    projection,
  );
  const refFrames = new Map(reference.map((frame) => [frame.frameId, frame]));
  const attFrames = new Map(attempt.map((frame) => [frame.frameId, frame]));
  const supportedPath =
    analysis.alignment.status !== 'UNAVAILABLE' &&
    analysis.alignment.algorithm_version === 'p4-internal-angle-dtw-v1' &&
    analysis.alignment.pairs.length <= 600 &&
    analysis.alignment.pairs.every(([r, a]) => refFrames.get(r)?.usable && attFrames.get(a)?.usable);
  let alignment = supportedPath
    ? {
        algorithmVersion: analysis.alignment.algorithm_version,
        pairs: analysis.alignment.pairs,
        ...(analysis.alignment.status === 'PARTIAL' ? { coverage: 'PARTIAL' as const } : {}),
      }
    : null;
  if (alignment) {
    try {
      resolvePhasePath(reference, attempt, alignment);
    } catch {
      alignment = null;
    }
  }
  const refAngles = new Map(analysis.prepared.reference_angles.map((row) => [row.frame_index, row]));
  const attAngles = new Map(analysis.prepared.attempt_angles.map((row) => [row.frame_index, row]));
  const differences: SuppliedDifference[] | null = alignment
    ? alignment.pairs.map(([r, a]) => {
        const ref = refAngles.get(r),
          att = attAngles.get(a);
        const difference = (x: number | null | undefined, y: number | null | undefined) =>
          x == null || y == null ? null : y - x;
        return {
          referenceId: r,
          attemptId: a,
          referenceMs: refFrames.get(r)!.tMs,
          attemptMs: attFrames.get(a)!.tMs,
          signedDegrees: difference(ref?.left_deg, att?.left_deg),
          rightSignedDegrees: difference(ref?.right_deg, att?.right_deg),
        };
      })
    : null;
  const input = {
    sourceKey,
    reference,
    attempt,
    edges: profile.display_edges,
    provenance: 'APPROVED_INPUT' as const,
    pause: {
      durationMs: analysis.pause.longest_ms,
      version: analysis.pause.algorithm_version,
      reason: analysis.pause.reason_codes.join(', '),
      intervals: analysis.pause.intervals.map((p) => ({ startMs: p.start_ms, endMs: p.end_ms })),
    },
  };
  const limitations = replayLimitations(input, alignment);
  const incomplete = limitations.length > 0 || [...reference, ...attempt].some((frame) => !frame.usable);
  return snapshot({
    ...base,
    status: incomplete ? 'incomplete' : 'ready',
    gate: 'ASSESSABLE',
    reason: incomplete ? limitations.join(' ') || 'Some observations are unavailable.' : undefined,
    input,
    alignment,
    differences,
    evidence: [...evidenceFor(analysis), ...humanEvidence],
  });
}
