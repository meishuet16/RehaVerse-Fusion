import type {
  AnalysisView,
  Binding,
  ReviewHistory,
  ReviewReceipt as WireReceipt,
  SessionView,
} from '../../../../../contracts/shared/v1/shared';
import { ApiError, apiGetEnvelope, apiPostEnvelope } from '../../../shared/services/apiClient';
import {
  adaptSharedReplay,
  hasApprovedSequenceSources,
  isSharedAnalysisV1,
  isSharedReviewHistoryV1,
  isSharedReviewReceiptV1,
  isSharedSessionResponseV1,
  loadSavedSessions,
  validSavedSnapshot,
} from '../../replay';
import type { DisplayProjection, SavedReplaySnapshot } from '../../replay';
import type { ReviewDraft, ReviewOutcome, ReviewView } from '../ReviewPanel';

function invalid(): never {
  throw new ApiError(502, 'INVALID_RESPONSE', 'Review data is unavailable.', null);
}
function sameBinding(a: Binding, b: Binding) {
  return (
    a.session_id === b.session_id &&
    a.analysis_id === b.analysis_id &&
    a.reference_id === b.reference_id &&
    a.reference_revision === b.reference_revision &&
    a.exercise_id === b.exercise_id
  );
}
function timestamp(value: string) {
  return /T.*(Z|[+-]\d\d:\d\d)$/.test(value) && Number.isFinite(Date.parse(value));
}
function path(id: string) {
  return '/sessions/' + encodeURIComponent(id);
}

export async function loadReviewSessions(signal: AbortSignal): Promise<SessionView[]> {
  return loadSavedSessions(signal);
}

export function decodeHistory(value: unknown, analysis: AnalysisView): ReviewHistory {
  if (!hasApprovedSequenceSources(analysis)) invalid();
  if (
    !value ||
    typeof value !== 'object' ||
    !('data' in value) ||
    !('request_id' in value) ||
    !(value.request_id === null || typeof value.request_id === 'string') ||
    Object.keys(value).some((key) => key !== 'data' && key !== 'request_id') ||
    !isSharedReviewHistoryV1(value.data)
  )
    invalid();
  const history = value.data;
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
    history.revision !== history.events.length ||
    history.original_statements.length !== analysis.statements.length ||
    history.original_statements.some((s, i) => statementKey(s) !== statementKey(analysis.statements[i]))
  )
    invalid();
  const events = new Set<string>();
  const statements = new Set(analysis.statements.map((s) => s.statement_id));
  history.events.forEach((event, i) => {
    if (
      !sameBinding(event.binding, analysis.binding) ||
      event.revision !== i + 1 ||
      events.has(event.event_id) ||
      !timestamp(event.created_at) ||
      (event.action === 'NOTE'
        ? event.statement_id !== null || event.supersedes_id !== null
        : !event.statement_id || !statements.has(event.statement_id)) ||
      (event.supersedes_id !== null &&
        !history.events
          .slice(0, i)
          .some((e) => e.event_id === event.supersedes_id && e.statement_id === event.statement_id))
    )
      invalid();
    events.add(event.event_id);
  });
  return history;
}

export function reviewView(history: ReviewHistory): ReviewView {
  const latest = new Map<string, string>();
  history.events.forEach((e) => {
    if (e.statement_id) latest.set(e.statement_id, e.event_id);
  });
  return {
    sessionId: history.binding.session_id,
    analysisId: history.binding.analysis_id,
    referenceRevision: history.binding.reference_revision,
    revision: history.revision,
    canWrite: true,
    statements: history.original_statements.map((s) => ({
      id: s.statement_id,
      text: s.text,
      source: s.source,
      version: [...new Set(s.source_refs.map((r) => r.version))].join(', ') || 'Unavailable',
      uncertainty: s.uncertainty ?? 'Uncertainty unavailable',
      refs: s.source_refs.map((r) => ({ ...r, field: r.field ?? '' })),
    })),
    history: history.events.map((e) => ({
      id: e.event_id,
      action: e.action,
      text: e.text,
      reason: e.reason,
      reviewer: e.reviewer_pseudonym ?? 'Unavailable',
      time: e.created_at,
      sequence: e.revision,
      statementId: e.statement_id,
      superseded: !!e.statement_id && latest.get(e.statement_id) !== e.event_id,
    })),
  };
}

export interface ReviewSelection {
  session: SessionView;
  analysis: AnalysisView;
  history: ReviewHistory;
  snapshot: SavedReplaySnapshot;
}

export async function loadReviewSelection(
  id: string,
  signal: AbortSignal,
  projection?: DisplayProjection,
): Promise<ReviewSelection> {
  const sessionResponse = await apiGetEnvelope<unknown>(path(id), { signal });
  if (!isSharedSessionResponseV1(sessionResponse)) invalid();
  const session = sessionResponse.data;
  if (session.binding.session_id !== id || !timestamp(session.created_at)) invalid();
  if (session.status !== 'SAVED')
    throw new ApiError(409, 'ANALYSIS_UNAVAILABLE', 'Saved analysis unavailable.', null);
  const replay = await apiGetEnvelope<unknown>(path(id) + '/replay', { signal });
  if (!replay || !isSharedAnalysisV1(replay.data)) invalid();
  const analysis = replay.data;
  if (
    !sameBinding(session.binding, analysis.binding) ||
    analysis.reference_quality.status !== 'ASSESSABLE' ||
    analysis.attempt_quality.status !== 'ASSESSABLE' ||
    !hasApprovedSequenceSources(analysis)
  )
    invalid();
  const historyResponse = await apiGetEnvelope<unknown>(path(id) + '/reviews', { signal });
  const history = decodeHistory(historyResponse, analysis);
  const snapshot = adaptSharedReplay(replay, session.binding, projection, historyResponse);
  if (
    !validSavedSnapshot(snapshot, snapshot) ||
    ((snapshot.view.status === 'ready' || snapshot.view.status === 'incomplete') &&
      snapshot.view.input.provenance !== 'APPROVED_INPUT')
  )
    invalid();
  return { session, analysis, history, snapshot };
}

export async function refreshReviewHistory(id: string, analysis: AnalysisView, signal: AbortSignal) {
  if (!hasApprovedSequenceSources(analysis) || analysis.binding.session_id !== id) invalid();
  return decodeHistory(await apiGetEnvelope<unknown>(path(id) + '/reviews', { signal }), analysis);
}

function validReceipt(receipt: WireReceipt, binding: Binding, draft: ReviewDraft) {
  return (
    !!receipt.event_id.trim() &&
    sameBinding(receipt.binding, binding) &&
    timestamp(receipt.created_at) &&
    receipt.revision === draft.expectedRevision + 1 &&
    receipt.action === draft.action &&
    receipt.statement_id === draft.statementId &&
    receipt.text === draft.text &&
    receipt.reason === draft.reason &&
    receipt.supersedes_id === (draft.supersedesId ?? null)
  );
}

export async function submitReview(
  analysis: AnalysisView,
  draft: ReviewDraft,
  signal: AbortSignal,
): Promise<ReviewOutcome> {
  if (!isSharedAnalysisV1(analysis)) return { ok: false, kind: 'validation' };
  const binding = analysis.binding;
  if (
    !hasApprovedSequenceSources(analysis) ||
    analysis.reference_quality.status !== 'ASSESSABLE' ||
    analysis.attempt_quality.status !== 'ASSESSABLE' ||
    !sameBinding(binding, analysis.prepared.binding) ||
    binding.exercise_id !== analysis.profile.exercise_id ||
    draft.analysisId !== binding.analysis_id ||
    draft.referenceRevision !== binding.reference_revision
  )
    return { ok: false, kind: 'validation' };
  try {
    const response = await apiPostEnvelope<unknown>(
      path(binding.session_id) + '/reviews',
      {
        action: draft.action,
        statement_id: draft.statementId,
        text: draft.text,
        reason: draft.reason,
        analysis_id: draft.analysisId,
        reference_revision: draft.referenceRevision,
        expected_revision: draft.expectedRevision,
        idempotency_key: draft.idempotencyKey,
        supersedes_id: draft.supersedesId ?? null,
      },
      { signal },
    );
    if (!isSharedReviewReceiptV1(response.data) || !validReceipt(response.data, binding, draft)) invalid();
    const receipt = response.data;
    return {
      ok: true,
      committed: {
        eventId: receipt.event_id,
        sessionId: receipt.binding.session_id,
        analysisId: receipt.binding.analysis_id,
        referenceRevision: receipt.binding.reference_revision,
        revision: receipt.revision,
      },
    };
  } catch (error) {
    if (signal.aborted) throw error;
    if (error instanceof ApiError) {
      if ([401, 403, 404].includes(error.status)) return { ok: false, kind: 'denied' };
      if (error.status === 409) return { ok: false, kind: 'conflict' };
      if (error.status === 422) return { ok: false, kind: 'validation' };
    }
    return { ok: false, kind: 'network' };
  }
}
