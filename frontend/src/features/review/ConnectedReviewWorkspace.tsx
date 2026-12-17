import { useCallback, useEffect, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import type { SessionView } from '../../../../contracts/shared/v1/shared';
import { useAuth } from '../auth';
import { adaptSharedReplay, MotionMirrorAction, validSavedSnapshot } from '../replay';
import type { DisplayProjection } from '../replay';
import { ApiError } from '../../shared/services/apiClient';
import { ReviewQueuePanel } from './ReviewQueuePanel';
import type { SavedReviewSession } from './ReviewQueuePanel';
import {
  loadReviewSelection,
  loadReviewSessions,
  refreshReviewHistory,
  reviewView,
  submitReview,
} from './lib/reviewApi';
import type { ReviewSelection } from './lib/reviewApi';

function sessionItem(session: SessionView, revision?: number): SavedReviewSession {
  const exercise =
    session.binding.exercise_id === 'FORWARD_ARM_RAISE' ? 'Forward arm raise' : 'Shoulder abduction';
  return {
    id: session.binding.session_id,
    analysisId: session.binding.analysis_id,
    referenceRevision: session.binding.reference_revision,
    saved: true,
    label: `${exercise} · ${session.binding.session_id}`,
    summary: `Session created ${new Date(session.created_at).toLocaleString()} · Saved analysis · ${revision === undefined ? 'Review status unavailable' : `Review activity: ${revision}`}`,
  };
}

function accessLost(error: unknown) {
  return error instanceof ApiError && [401, 403, 404].includes(error.status);
}
function message(error: unknown) {
  if (accessLost(error)) return 'Session review is unavailable or access was denied.';
  if (error instanceof ApiError && error.status === 409)
    return 'The saved analysis is unavailable for review.';
  if (error instanceof ApiError && error.code === 'INVALID_RESPONSE')
    return 'Session review data is invalid or incompatible.';
  return 'Session review could not be loaded. Try again.';
}

function SelectedSession({
  id,
  sessions,
  select,
  projection,
  onAccessLost,
}: {
  id: string;
  sessions: readonly SavedReviewSession[];
  select: (id: string) => void;
  projection?: DisplayProjection;
  onAccessLost: () => void;
}) {
  const [selection, setSelection] = useState<ReviewSelection | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);
  const active = useRef<AbortController | null>(null);
  useEffect(() => {
    const controller = new AbortController();
    active.current = controller;
    void loadReviewSelection(id, controller.signal, projection)
      .then((value) => {
        if (!controller.signal.aborted) setSelection(value);
      })
      .catch((cause: unknown) => {
        if (!controller.signal.aborted) {
          setError(message(cause));
          if (accessLost(cause)) onAccessLost();
        }
      });
    return () => {
      controller.abort();
      active.current?.abort();
    };
  }, [id, attempt, projection, onAccessLost]);

  const refresh = useCallback(async () => {
    if (!selection) throw new Error('No selected session');
    active.current?.abort();
    const controller = new AbortController();
    active.current = controller;
    try {
      const history = await refreshReviewHistory(id, selection.analysis, controller.signal);
      controller.signal.throwIfAborted();
      if (history.revision < selection.history.revision) throw new Error('Older review revision');
      const snapshot = adaptSharedReplay(
        { data: selection.analysis, request_id: null },
        selection.session.binding,
        projection,
        { data: history, request_id: null },
      );
      if (!validSavedSnapshot(snapshot, snapshot)) throw new Error('Invalid replay');
      setSelection({ ...selection, history, snapshot });
    } catch (cause) {
      if (!controller.signal.aborted && accessLost(cause)) {
        setSelection(null);
        setError(message(cause));
        onAccessLost();
      }
      throw cause;
    }
  }, [id, selection, projection, onAccessLost]);

  const submit = useCallback(
    async (draft: Parameters<typeof submitReview>[1], signal: AbortSignal) => {
      if (!selection) return { ok: false as const, kind: 'denied' as const };
      const result = await submitReview(selection.session.binding, draft, signal);
      if (!signal.aborted && !result.ok && result.kind === 'denied') {
        setSelection(null);
        setError('Session review is unavailable or access was denied.');
        onAccessLost();
      }
      return result;
    },
    [selection, onAccessLost],
  );

  const selectedItem = selection ? sessionItem(selection.session, selection.history.revision) : null;
  const items = selectedItem ? [...sessions.filter((s) => s.id !== id), selectedItem] : sessions;
  const view = selection ? reviewView(selection.history) : null;
  return (
    <>
      <ReviewQueuePanel
        queue={{ kind: 'ready', sessions: items }}
        selectedSessionId={selection ? id : null}
        select={select}
        detail={
          view && selection
            ? { sessionId: id, state: { kind: 'ready', view }, replay: selection.snapshot.view }
            : null
        }
        submit={submit}
        refresh={refresh}
      />
      {selection && <MotionMirrorAction sessionId={selection.session.binding.session_id} />}
      {!selection &&
        (error ? (
          <>
            <p role="alert">{error}</p>
            <button
              type="button"
              onClick={() => {
                setError(null);
                setAttempt((n) => n + 1);
              }}
            >
              Retry session
            </button>
          </>
        ) : (
          <p role="status">Loading selected session review…</p>
        ))}
    </>
  );
}

/** Uses the existing authorized session list and review endpoints. The UI gate
 * controls presentation only. Each API request still requires server authorization.
 */
export function ConnectedReviewWorkspace({ projection }: { projection?: DisplayProjection }) {
  const { user } = useAuth();
  if (user?.role !== 'Supervisor') return <p role="alert">Supervisor sign-in required.</p>;
  return (
    <AuthenticatedReviewWorkspace key={JSON.stringify([user.email, user.role])} projection={projection} />
  );
}

function AuthenticatedReviewWorkspace({ projection }: { projection?: DisplayProjection }) {
  const [params, setParams] = useSearchParams();
  const selected = params.getAll('sessionId');
  const id = selected.length === 1 ? selected[0] : null;
  const [sessions, setSessions] = useState<SessionView[] | null>(null);
  const [queueError, setQueueError] = useState<string | null>(null);
  const [queueDenied, setQueueDenied] = useState(false);
  const [queueAttempt, setQueueAttempt] = useState(0);
  const queueRequest = useRef<AbortController | null>(null);
  const onAccessLost = useCallback(() => {
    queueRequest.current?.abort();
    setSessions([]);
    setQueueError('Session queue access is unavailable. Refresh to try again.');
  }, []);
  useEffect(() => {
    const controller = new AbortController();
    queueRequest.current = controller;
    void loadReviewSessions(controller.signal)
      .then((value) => {
        if (!controller.signal.aborted) setSessions(value);
      })
      .catch((cause: unknown) => {
        if (!controller.signal.aborted) {
          setSessions([]);
          setQueueError(message(cause));
          if (accessLost(cause)) setQueueDenied(true);
        }
      });
    return () => controller.abort();
  }, [queueAttempt]);
  const select = (sessionId: string) => setParams({ tab: 'reviews', sessionId });
  const items = (sessions ?? []).map((s) => sessionItem(s));
  return (
    <section aria-label="Supervisor session reviews">
      {queueError && (
        <>
          <p role="alert">{queueError}</p>
          <button
            type="button"
            onClick={() => {
              setSessions(null);
              setQueueError(null);
              setQueueDenied(false);
              setQueueAttempt((n) => n + 1);
            }}
          >
            Retry queue
          </button>
        </>
      )}
      {!sessions && <p role="status">Loading session queue…</p>}
      {selected.length > 1 && <p role="alert">Choose one session to review.</p>}
      {selected.length === 1 && (!id || id !== id.trim() || id === '.' || id === '..') && (
        <p role="alert">Invalid session identifier.</p>
      )}
      {!queueDenied && id && id === id.trim() && id !== '.' && id !== '..' ? (
        <SelectedSession
          key={id}
          id={id}
          sessions={items}
          select={select}
          projection={projection}
          onAccessLost={onAccessLost}
        />
      ) : !queueError && !queueDenied ? (
        sessions && (
          <ReviewQueuePanel
            queue={items.length ? { kind: 'ready', sessions: items } : { kind: 'empty' }}
            select={select}
          />
        )
      ) : null}
    </section>
  );
}
