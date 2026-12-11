import { ArrowRight, History } from 'lucide-react';
import { useState } from 'react';
import { paths } from '../../app/routes/navigation';
import { ButtonLink, Card, EmptyState, PageHeader, Tabs } from '../../shared/components';
import './SessionsPage.css';

const filters = [
  { id: 'all', label: 'All sessions' },
  { id: 'awaiting', label: 'Awaiting review' },
  { id: 'reviewed', label: 'Reviewed' },
];

function SessionList() {
  return (
    <div className="rv-session-list">
      <div className="rv-session-list__head" aria-hidden="true">
        <span>Exercise</span>
        <span>Date</span>
        <span>Assessment</span>
        <span>Review</span>
      </div>
      <EmptyState
        icon={<History />}
        title="No exercise sessions recorded yet"
        description="After you record and save a session, it will appear here with its feedback, MotionMirror replay and supervisor review status."
        action={
          <ButtonLink to={paths.exercises} variant="primary" trailingIcon={<ArrowRight />}>
            Start a Session
          </ButtonLink>
        }
      />
    </div>
  );
}

export default function SessionsPage() {
  const [filter, setFilter] = useState('all');

  return (
    <>
      <PageHeader
        eyebrow="History"
        title="My Sessions"
        description="Review your saved exercise sessions, their feedback and any notes from your supervisor."
      />
      <Card>
        <Tabs
          label="Filter sessions"
          value={filter}
          onChange={setFilter}
          items={filters.map((item) => ({ ...item, content: <SessionList /> }))}
        />
      </Card>
    </>
  );
}
