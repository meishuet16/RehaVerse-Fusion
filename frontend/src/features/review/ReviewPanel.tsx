import { useEffect, useRef, useState } from 'react';
import { Button, Card } from '../../shared/components';
import { reviewIdentity, validReviewView } from './lib/reviewView';
import './Review.css';

/** Presentation model derived from the validated shared review contract. */
export interface ReviewView {
  sessionId: string;
  analysisId: string;
  referenceRevision: number;
  revision: number;
  canWrite: boolean;
  statements: readonly {
    id: string;
    text: string;
    source: string;
    version: string;
    uncertainty: string;
    refs?: readonly { kind: string; id: string; field: string; version: string; resolved: boolean }[];
  }[];
  history: readonly {
    id: string;
    action: string;
    text: string;
    reason: string;
    reviewer: string;
    time: string;
    superseded: boolean;
    statementId?: string | null;
    sequence?: number;
    version?: string;
  }[];
}
export interface ReviewDraft {
  action: 'NOTE' | 'CORRECT' | 'DISMISS';
  statementId: string | null;
  text: string;
  reason: string;
  analysisId: string;
  referenceRevision: number;
  expectedRevision: number;
  idempotencyKey: string;
  supersedesId?: string | null;
}
export interface ReviewReceipt {
  eventId: string;
  sessionId: string;
  analysisId: string;
  referenceRevision: number;
  revision: number;
}
export type ReviewOutcome =
  | { ok: true; committed: ReviewReceipt }
  | { ok: false; kind: 'network' | 'conflict' | 'denied' | 'deleted' | 'validation' };
export type ReviewSubmit = (draft: ReviewDraft, signal: AbortSignal) => Promise<ReviewOutcome>;
export type ReviewPanelState =
  { kind: 'ready'; view: ReviewView } | { kind: 'empty' | 'loading' | 'denied' | 'deleted' | 'error' };

function ReadOnlyRefresh({ refresh }: { refresh: () => void | Promise<void> }) {
  const [pending, setPending] = useState(false);
  const [failed, setFailed] = useState(false);
  return (
    <>
      <Button
        disabled={pending}
        onClick={async () => {
          setPending(true);
          setFailed(false);
          try {
            await refresh();
          } catch {
            setFailed(true);
          } finally {
            setPending(false);
          }
        }}
      >
        Refresh session
      </Button>
      {failed && <p role="alert">Session refresh failed.</p>}
    </>
  );
}

function Editor({
  view,
  submit,
  refresh,
  onAccessLost,
}: {
  view: ReviewView;
  submit: ReviewSubmit;
  refresh?: () => void | Promise<void>;
  onAccessLost: (kind: 'denied' | 'deleted') => void;
}) {
  const [action, setAction] = useState<ReviewDraft['action']>('NOTE');
  const [statementId, setStatementId] = useState('');
  const [text, setText] = useState(''),
    [reason, setReason] = useState('');
  const [pending, setPending] = useState(false),
    [message, setMessage] = useState('');
  const busy = useRef(false),
    alive = useRef(true);
  const retry = useRef<{ signature: string; key: string } | null>(null);
  const [confirmed, setConfirmed] = useState(false);
  const [blockedRevision, setBlockedRevision] = useState<number | null>(null);
  const [reconsider, setReconsider] = useState(false);
  const [conflictRefreshed, setConflictRefreshed] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const mustRefresh = reconsider || (blockedRevision !== null && view.revision <= blockedRevision);
  const active = useRef<AbortController | null>(null);
  const revision = useRef(view.revision);
  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
      active.current?.abort();
    };
  }, []);
  useEffect(() => {
    if (revision.current !== view.revision) {
      revision.current = view.revision;
      active.current?.abort();
      busy.current = false;
      setPending(false);
      setConfirmed(false);
      retry.current = null;
      setMessage((previous) =>
        previous.startsWith('Review saved.')
          ? previous
          : 'Session revision refreshed. Check your retained draft before submitting.',
      );
    }
  }, [view.revision]);
  async function save(event: React.FormEvent) {
    event.preventDefault();
    if (busy.current || !view.canWrite || mustRefresh || refreshing) return;
    if (
      !['NOTE', 'CORRECT', 'DISMISS'].includes(action) ||
      text.length > 2000 ||
      reason.length > 1000 ||
      (action !== 'DISMISS' && !text.trim()) ||
      (action !== 'NOTE' &&
        (!confirmed || !reason.trim() || !view.statements.some((s) => s.id === statementId)))
    ) {
      setMessage('Review not saved: complete the statement, text and explanation fields.');
      (event.currentTarget as HTMLFormElement).querySelector<HTMLElement>('select')?.focus();
      return;
    }
    const payload = {
      action,
      statementId: action === 'NOTE' ? null : statementId,
      text,
      reason,
      analysisId: view.analysisId,
      referenceRevision: view.referenceRevision,
      expectedRevision: view.revision,
      supersedesId:
        action === 'NOTE'
          ? null
          : ([...view.history]
              .reverse()
              .find((entry) => entry.statementId === statementId && !entry.superseded)?.id ?? null),
    };
    const signature = JSON.stringify(payload);
    if (retry.current?.signature !== signature) retry.current = { signature, key: crypto.randomUUID() };
    const key = retry.current.key;
    busy.current = true;
    setPending(true);
    setMessage('');
    const request = new AbortController();
    active.current = request;
    try {
      const result = await submit({ ...payload, idempotencyKey: key }, request.signal);
      if (!alive.current || request.signal.aborted) return;
      if (result.ok) {
        const receipt = result.committed;
        if (
          !receipt ||
          typeof receipt.eventId !== 'string' ||
          !receipt.eventId.trim() ||
          receipt.sessionId !== view.sessionId ||
          receipt.analysisId !== view.analysisId ||
          receipt.referenceRevision !== view.referenceRevision ||
          receipt.revision !== view.revision + 1
        ) {
          setMessage('Review not saved: invalid commit confirmation. Your draft is retained.');
          return;
        }
        setText('');
        setReason('');
        setConfirmed(false);
        setBlockedRevision(view.revision);
        setMessage('Review saved.');
        retry.current = null;
        if (refresh) {
          try {
            await refresh();
          } catch {
            if (alive.current) setMessage('Review saved. History refresh failed; use Refresh session.');
          }
        }
      } else if (result.kind === 'denied' || result.kind === 'deleted') {
        onAccessLost(result.kind);
      } else {
        if (result.kind === 'conflict') {
          setBlockedRevision(view.revision);
          setReconsider(true);
          setConflictRefreshed(false);
          if (refresh) {
            try {
              await refresh();
              if (alive.current) setConflictRefreshed(true);
            } catch {
              // Keep the draft blocked until an authorized refresh succeeds.
            }
          }
        }
        if (alive.current)
          setMessage(
            result.kind === 'network'
              ? 'Review confirmation unavailable (network or invalid response). Your draft is retained. Retry the same request.'
              : `Review not saved: ${result.kind}.${result.kind === 'conflict' ? ' The record changed. Review the current history before resubmitting.' : ''}`,
          );
      }
    } catch {
      if (alive.current && !request.signal.aborted)
        setMessage(
          'Review confirmation unavailable (network). Your draft is retained. Retry the same request.',
        );
    } finally {
      if (active.current === request) {
        busy.current = false;
        if (alive.current) setPending(false);
      }
    }
  }
  return (
    <form className="rv-review__form" aria-label="Feedback review" onSubmit={save}>
      <label>
        Action{' '}
        <select
          className="rv-select"
          value={action}
          disabled={pending}
          onChange={(e) => {
            setAction(e.target.value as ReviewDraft['action']);
            setConfirmed(false);
          }}
        >
          <option value="NOTE">Add note</option>
          <option value="CORRECT">Correct statement</option>
          <option value="DISMISS">Dismiss statement</option>
        </select>
      </label>
      {action !== 'NOTE' && (
        <label>
          Statement{' '}
          <select
            className="rv-select"
            value={statementId}
            disabled={pending}
            onChange={(e) => {
              setStatementId(e.target.value);
              setConfirmed(false);
            }}
          >
            <option value="">Choose a statement</option>
            {view.statements.map((s) => (
              <option key={s.id} value={s.id}>
                {s.text}
              </option>
            ))}
          </select>
        </label>
      )}
      <label>
        Review text{' '}
        <textarea
          maxLength={2000}
          value={text}
          disabled={pending}
          onChange={(e) => {
            setText(e.target.value);
            setConfirmed(false);
          }}
        />
      </label>
      <label>
        Explanation{' '}
        <textarea
          maxLength={1000}
          value={reason}
          disabled={pending}
          onChange={(e) => {
            setReason(e.target.value);
            setConfirmed(false);
          }}
        />
      </label>
      <p>Human notes remain separate from the original automated output.</p>
      {action !== 'NOTE' && (
        <label className="rv-review__confirmation">
          <input
            type="checkbox"
            checked={confirmed}
            disabled={pending}
            onChange={(event) => setConfirmed(event.target.checked)}
          />
          Confirm this human {action === 'DISMISS' ? 'dismissal' : 'correction'}; the original remains in the
          audit. Dismiss does not delete the session.
        </label>
      )}
      {mustRefresh && (
        <p role="status">
          Refresh the session revision before another submission. Your remaining draft is retained.
        </p>
      )}
      {reconsider && conflictRefreshed && (
        <Button
          type="button"
          variant="secondary"
          onClick={() => {
            setReconsider(false);
            setBlockedRevision(null);
            setConfirmed(false);
            retry.current = null;
            setMessage('History refreshed. Check your retained draft before submitting.');
          }}
        >
          I have reviewed the updated history
        </Button>
      )}
      <Button type="submit" disabled={pending || mustRefresh || refreshing}>
        {pending ? 'Saving…' : 'Save review'}
      </Button>
      {refresh && (
        <Button
          type="button"
          variant="secondary"
          disabled={pending || refreshing}
          onClick={async () => {
            setRefreshing(true);
            try {
              await refresh();
              if (alive.current && reconsider) setConflictRefreshed(true);
            } catch {
              if (alive.current) setMessage('Session refresh failed. Your draft is retained.');
            } finally {
              if (alive.current) setRefreshing(false);
            }
          }}
        >
          Refresh session
        </Button>
      )}
      {message && <p role={message.startsWith('Review saved.') ? 'status' : 'alert'}>{message}</p>}
    </form>
  );
}

export function ReviewPanel({
  state,
  submit,
  refresh,
  onAccessLost,
}: {
  state: ReviewPanelState;
  submit?: ReviewSubmit;
  refresh?: () => void | Promise<void>;
  onAccessLost?: (kind: 'denied' | 'deleted') => void;
}) {
  const [lost, setLost] = useState<{ identity: string; kind: 'denied' | 'deleted' } | null>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const identity = state.kind === 'ready' && state.view ? reviewIdentity(state.view) : state.kind;
  useEffect(() => {
    heading.current?.focus();
  }, [identity]);
  if (state.kind !== 'ready') return <p role="status">Session review: {state.kind}.</p>;
  if (!validReviewView(state.view)) return <p role="alert">Session review unavailable: invalid payload.</p>;
  if (lost?.identity === identity) return <p role="alert">Session review: {lost.kind}.</p>;
  const view = state.view;
  return (
    <Card className="rv-review">
      <h2 ref={heading} tabIndex={-1}>
        Saved session review
      </h2>
      <p>
        Session {view.sessionId}; analysis {view.analysisId}; reference revision {view.referenceRevision}
      </p>
      <section aria-label="Original automated feedback">
        {view.statements.map((s) => (
          <article key={s.id}>
            <h3>{s.source}</h3>
            <p>{s.text}</p>
            <p>Version: {s.version || 'Unavailable'}</p>
            <p>{s.uncertainty || 'Uncertainty unavailable'}</p>
            {!s.refs?.length && <p>Source reference unavailable.</p>}
            <ul>
              {s.refs?.map((ref, i) => (
                <li key={i}>
                  {ref.kind}: {ref.id}
                  {ref.field && ` · ${ref.field}`} · {ref.version}
                  {!ref.resolved && ' — Source unavailable'}
                </li>
              ))}
            </ul>
            {view.history
              .filter((entry) => !entry.superseded && entry.statementId === s.id && entry.action !== 'NOTE')
              .map((entry) => (
                <p key={entry.id}>
                  Human review status: {entry.action === 'DISMISS' ? 'Dismissed' : 'Corrected'}. Original
                  automated statement retained.
                </p>
              ))}
          </article>
        ))}
      </section>
      <section aria-label="Human review history">
        {!view.history.length && <p>No human review yet.</p>}
        {(view.history.every((entry) => entry.sequence !== undefined)
          ? [...view.history].sort((a, b) => a.sequence! - b.sequence!)
          : view.history
        ).map((entry) => (
          <article key={entry.id}>
            <h3>Human note — {entry.action}</h3>
            <p>Source: HUMAN_NOTE — {entry.version || 'Version unavailable'}</p>
            <p>
              {entry.reviewer || 'Reviewer unavailable'} — <time dateTime={entry.time}>{entry.time}</time>
              {entry.superseded && ' — Superseded'}
            </p>
            <p>{entry.text}</p>
            <p>{entry.reason}</p>
            <p>
              {entry.statementId
                ? 'Statement: ' + entry.statementId
                : entry.action === 'NOTE'
                  ? 'General note'
                  : 'Statement link unavailable'}
            </p>
            <p>
              {entry.sequence === undefined
                ? 'Server sequence unavailable'
                : 'Server sequence: ' + entry.sequence}
            </p>
          </article>
        ))}
      </section>
      {view.canWrite && submit ? (
        <Editor
          key={identity}
          view={view}
          submit={submit}
          refresh={refresh}
          onAccessLost={(kind) => {
            setLost({ identity, kind });
            onAccessLost?.(kind);
          }}
        />
      ) : (
        <>
          <p>Read-only human review.</p>
          {refresh && <ReadOnlyRefresh refresh={refresh} />}
        </>
      )}
    </Card>
  );
}

export function SessionReviewQueue({
  sessions,
  select,
  selectedId,
}: {
  sessions: readonly { id: string; label: string; summary?: string }[];
  select: (id: string) => void;
  selectedId?: string | null;
}) {
  return (
    <section className="rv-assigned-review-queue" aria-label="Available saved sessions">
      {sessions.length ? (
        <ul>
          {sessions.map((s) => (
            <li key={s.id}>
              <Button
                type="button"
                aria-current={selectedId === s.id ? 'true' : undefined}
                onClick={() => select(s.id)}
              >
                {s.label}
              </Button>
              {s.summary && <p className="rv-review-queue__summary">{s.summary}</p>}
            </li>
          ))}
        </ul>
      ) : (
        <p>No saved sessions available.</p>
      )}
    </section>
  );
}
