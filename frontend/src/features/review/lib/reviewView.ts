import type { ReviewView } from '../ReviewPanel';

/** Private presentation identity, not a server auth/session contract. */
export function reviewIdentity(view: Pick<ReviewView, 'sessionId' | 'analysisId' | 'referenceRevision'>) {
  return JSON.stringify([view.sessionId, view.analysisId, view.referenceRevision]);
}

export function validReviewView(view: ReviewView): boolean {
  if (
    !view ||
    ![view.sessionId, view.analysisId].every((id) => typeof id === 'string' && id.trim()) ||
    !Number.isSafeInteger(view.referenceRevision) ||
    view.referenceRevision < 1 ||
    !Number.isSafeInteger(view.revision) ||
    view.revision < 0 ||
    typeof view.canWrite !== 'boolean' ||
    !Array.isArray(view.statements) ||
    !Array.isArray(view.history)
  )
    return false;
  const ids = new Set<string>();
  for (const statement of view.statements) {
    if (
      !statement ||
      ![statement.id, statement.text, statement.version, statement.uncertainty].every(
        (v) => typeof v === 'string',
      ) ||
      !statement.id.trim() ||
      ids.has(statement.id) ||
      !['MEASURED', 'FUZZY_RULE', 'LEARNED_ESTIMATE'].includes(statement.source) ||
      (statement.refs !== undefined &&
        (!Array.isArray(statement.refs) ||
          statement.refs.some(
            (ref: NonNullable<ReviewView['statements'][number]['refs']>[number]) =>
              !ref ||
              ![ref.kind, ref.id, ref.field, ref.version].every((v) => typeof v === 'string') ||
              typeof ref.resolved !== 'boolean',
          )))
    )
      return false;
    ids.add(statement.id);
  }
  const eventIds = new Set<string>(),
    effectiveTargets = new Set<string>();
  for (const event of view.history) {
    if (
      !event ||
      ![event.id, event.text, event.reason, event.reviewer, event.time].every((v) => typeof v === 'string') ||
      !event.id.trim() ||
      eventIds.has(event.id) ||
      !['NOTE', 'CORRECT', 'DISMISS'].includes(event.action) ||
      typeof event.superseded !== 'boolean' ||
      !/T.*(Z|[+-]\d\d:\d\d)$/.test(event.time) ||
      !Number.isFinite(Date.parse(event.time)) ||
      (event.sequence !== undefined && (!Number.isSafeInteger(event.sequence) || event.sequence < 1)) ||
      (event.statementId != null && !ids.has(event.statementId))
    )
      return false;
    if (!event.superseded && event.statementId) {
      if (effectiveTargets.has(event.statementId)) return false;
      effectiveTargets.add(event.statementId);
    }
    eventIds.add(event.id);
  }
  return true;
}
