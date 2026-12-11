import { useEffect, useRef, useState } from 'react';
import { Button, Card } from '../../shared/components';

/** Internal presentation props only. Server/approved shared adapters are still pending. */
export interface ReviewView {
  sessionId: string;
  analysisId: string;
  referenceRevision: number;
  revision: number;
  canWrite: boolean;
  statements: readonly { id: string; text: string; source: string; version: string; uncertainty: string }[];
  history: readonly {
    id: string;
    action: string;
    text: string;
    reason: string;
    reviewer: string;
    time: string;
    superseded: boolean;
  }[];
}
export interface ReviewDraft {
  action: 'NOTE' | 'CORRECT' | 'DISMISS';
  statementId: string | null;
  text: string;
  reason: string;
  analysisId: string;
  expectedRevision: number;
  idempotencyKey: string;
}
type Outcome = { ok: true } | { ok: false; kind: 'network' | 'conflict' | 'denied' | 'deleted' };
type Submit = (draft: ReviewDraft) => Promise<Outcome>;

function Editor({ view, submit, refresh }: { view: ReviewView; submit: Submit; refresh?: () => void }) {
  const [action, setAction] = useState<ReviewDraft['action']>('NOTE');
  const [statementId, setStatementId] = useState('');
  const [text, setText] = useState(''),
    [reason, setReason] = useState('');
  const [pending, setPending] = useState(false),
    [message, setMessage] = useState('');
  const busy = useRef(false),
    alive = useRef(true);
  const retry = useRef<{ signature: string; key: string } | null>(null);
  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
    };
  }, []);
  async function save(event: React.FormEvent) {
    event.preventDefault();
    if (busy.current || !view.canWrite) return;
    if (
      text.length > 2000 ||
      reason.length > 1000 ||
      (action !== 'DISMISS' && !text.trim()) ||
      (action !== 'NOTE' && (!reason.trim() || !view.statements.some((s) => s.id === statementId)))
    ) {
      setMessage('Review not saved: complete the statement, text and explanation fields.');
      return;
    }
    const payload = {
      action,
      statementId: action === 'NOTE' ? null : statementId,
      text,
      reason,
      analysisId: view.analysisId,
      expectedRevision: view.revision,
    };
    const signature = JSON.stringify(payload);
    if (retry.current?.signature !== signature) retry.current = { signature, key: crypto.randomUUID() };
    const key = retry.current.key;
    busy.current = true;
    setPending(true);
    setMessage('');
    try {
      const result = await submit({ ...payload, idempotencyKey: key });
      if (!alive.current) return;
      if (result.ok) {
        setText('');
        setReason('');
        setMessage('Review saved.');
        retry.current = null;
      } else
        setMessage(
          `Review not saved: ${result.kind}.${result.kind === 'conflict' ? ' Refresh the session revision before retrying.' : ''}`,
        );
    } catch {
      if (alive.current) setMessage('Review not saved: network. Your draft is retained.');
    } finally {
      busy.current = false;
      if (alive.current) setPending(false);
    }
  }
  return (
    <form aria-label="Feedback review" onSubmit={save}>
      <label>
        Action{' '}
        <select
          value={action}
          disabled={pending}
          onChange={(e) => setAction(e.target.value as ReviewDraft['action'])}
        >
          <option value="NOTE">Add note</option>
          <option value="CORRECT">Correct statement</option>
          <option value="DISMISS">Dismiss statement</option>
        </select>
      </label>
      {action !== 'NOTE' && (
        <label>
          Statement{' '}
          <select value={statementId} disabled={pending} onChange={(e) => setStatementId(e.target.value)}>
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
          onChange={(e) => setText(e.target.value)}
        />
      </label>
      <label>
        Explanation{' '}
        <textarea
          maxLength={1000}
          value={reason}
          disabled={pending}
          onChange={(e) => setReason(e.target.value)}
        />
      </label>
      <p>Human notes remain separate from the original automated output.</p>
      <Button type="submit" disabled={pending}>
        {pending ? 'Saving…' : 'Save review'}
      </Button>
      {refresh && (
        <Button type="button" variant="secondary" disabled={pending} onClick={refresh}>
          Refresh session
        </Button>
      )}
      {message && <p role={message === 'Review saved.' ? 'status' : 'alert'}>{message}</p>}
    </form>
  );
}

export function ReviewPanel({
  state,
  submit,
  refresh,
}: {
  state: { kind: 'ready'; view: ReviewView } | { kind: 'empty' | 'loading' | 'denied' | 'deleted' | 'error' };
  submit?: Submit;
  refresh?: () => void;
}) {
  if (state.kind !== 'ready') return <p role="status">Session review: {state.kind}.</p>;
  const view = state.view;
  return (
    <Card>
      <h2>Saved session review</h2>
      <p>
        Session {view.sessionId}; analysis {view.analysisId}; reference revision {view.referenceRevision}
      </p>
      <section aria-label="Original automated feedback">
        {view.statements.map((s) => (
          <article key={s.id}>
            <h3>{s.source}</h3>
            <p>{s.text}</p>
            <p>Version: {s.version}</p>
            <p>{s.uncertainty}</p>
          </article>
        ))}
      </section>
      <section aria-label="Human review history">
        {!view.history.length && <p>No human review yet.</p>}
        {view.history.map((entry) => (
          <article key={entry.id}>
            <h3>Human note — {entry.action}</h3>
            <p>
              {entry.reviewer} — {entry.time}
              {entry.superseded && ' — Superseded'}
            </p>
            <p>{entry.text}</p>
            <p>{entry.reason}</p>
          </article>
        ))}
      </section>
      {view.canWrite && submit ? (
        <Editor key={`${view.sessionId}:${view.analysisId}`} view={view} submit={submit} refresh={refresh} />
      ) : (
        <p>Read-only human review.</p>
      )}
    </Card>
  );
}

export function SessionReviewQueue({
  sessions,
  select,
}: {
  sessions: readonly { id: string; label: string }[];
  select: (id: string) => void;
}) {
  return (
    <section aria-label="Assigned saved sessions">
      {sessions.length ? (
        <ul>
          {sessions.map((s) => (
            <li key={s.id}>
              <button type="button" onClick={() => select(s.id)}>
                {s.label}
              </button>
            </li>
          ))}
        </ul>
      ) : (
        <p>No assigned sessions awaiting review.</p>
      )}
    </section>
  );
}
