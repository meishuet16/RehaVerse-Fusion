import { ArrowRight, History } from 'lucide-react';
import { useEffect, useState } from 'react';
import type { SessionView } from '../../../../contracts/shared/v1/shared';
import { paths } from '../../app/routes/navigation';
import { Button, ButtonLink, Card, EmptyState, PageHeader, Tabs } from '../../shared/components';
import { ApiError } from '../../shared/services/apiClient';
import { useAuth } from '../auth';
import { loadSavedSessions, MotionMirrorAction } from '../replay';
import './SessionsPage.css';

const filters = [
  { id: 'all', label: 'All sessions' },
  { id: 'awaiting', label: 'Awaiting review' },
  { id: 'reviewed', label: 'Reviewed' },
];

type ListState =
  { kind: 'loading' } | { kind: 'ready'; sessions: SessionView[] } | { kind: 'denied' | 'error' };

function SessionList({ state, filter, retry }: { state: ListState; filter: string; retry: () => void }) {
  if (state.kind === 'loading') return <p role="status">Loading saved sessions…</p>;
  if (state.kind === 'denied') return <p role="alert">Saved sessions are unavailable or access is denied.</p>;
  if (state.kind === 'error')
    return (
      <div>
        <p role="alert">Saved sessions could not be loaded.</p>
        <Button onClick={retry}>Retry</Button>
      </div>
    );
  if (state.kind !== 'ready') return null;
  if (!state.sessions.length)
    return (
      <EmptyState
        icon={<History />}
        title="No exercise sessions recorded yet"
        description="Saved exercise sessions will appear here when they are available."
        action={
          <ButtonLink to={paths.exercises} variant="primary" trailingIcon={<ArrowRight />}>
            Start a Session
          </ButtonLink>
        }
      />
    );
  if (filter !== 'all') return <p role="status">Review status is unavailable in the saved session list.</p>;
  return (
    <ul className="rv-session-list__items" aria-label="Saved sessions">
      {state.sessions.map((session) => (
        <li className="rv-session-list__item" key={session.binding.session_id}>
          <div>
            <strong>
              {session.binding.exercise_id === 'FORWARD_ARM_RAISE'
                ? 'Forward arm raise'
                : 'Shoulder abduction'}
            </strong>
            <p>Session {session.binding.session_id}</p>
          </div>
          <time dateTime={session.created_at}>{new Date(session.created_at).toLocaleString()}</time>
          <span>Saved analysis</span>
          <MotionMirrorAction sessionId={session.binding.session_id} />
        </li>
      ))}
    </ul>
  );
}

function AuthenticatedSessions() {
  const [filter, setFilter] = useState('all');
  const [state, setState] = useState<ListState>({ kind: 'loading' });
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    void loadSavedSessions(controller.signal)
      .then((sessions) => {
        if (!controller.signal.aborted) setState({ kind: 'ready', sessions });
      })
      .catch((error: unknown) => {
        if (!controller.signal.aborted)
          setState({
            kind: error instanceof ApiError && [401, 403, 404].includes(error.status) ? 'denied' : 'error',
          });
      });
    return () => controller.abort();
  }, [attempt]);
  const retry = () => {
    setState({ kind: 'loading' });
    setAttempt((n) => n + 1);
  };
  return (
    <Card>
      <Tabs
        label="Filter sessions"
        value={filter}
        onChange={setFilter}
        items={filters.map((item) => ({
          ...item,
          content: (
            <div className="rv-session-list">
              <SessionList state={state} filter={item.id} retry={retry} />
            </div>
          ),
        }))}
      />
    </Card>
  );
}

export default function SessionsPage() {
  const { user } = useAuth();
  return (
    <>
      <PageHeader
        eyebrow="History"
        title="My Sessions"
        description="Review your saved exercise sessions, their feedback and any notes from your supervisor."
      />
      {user ? (
        <AuthenticatedSessions key={JSON.stringify([user.email, user.role])} />
      ) : (
        <p role="alert">Sign-in required to view saved sessions.</p>
      )}
    </>
  );
}
