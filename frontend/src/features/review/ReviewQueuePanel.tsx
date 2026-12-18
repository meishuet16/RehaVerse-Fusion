import { useState } from 'react';
import { MessageSquareText } from 'lucide-react';
import { EmptyState, Tabs } from '../../shared/components';
import { ReplayWorkspace } from '../replay';
import type { ReplayViewState } from '../replay';
import { ReviewPanel, SessionReviewQueue } from './ReviewPanel';
import type { ReviewPanelState, ReviewSubmit, ReviewView } from './ReviewPanel';
import { reviewIdentity, validReviewView } from './lib/reviewView';

export interface SavedReviewSession {
  id: string;
  label: string;
  summary?: string;
  analysisId: string;
  referenceRevision: number;
  saved: true;
}
export type ReviewQueueState =
  | { kind: 'ready'; sessions: readonly SavedReviewSession[] }
  | { kind: 'empty' | 'loading' | 'denied' | 'error' };
export interface ReviewQueuePanelProps {
  queue?: ReviewQueueState;
  selectedSessionId?: string | null;
  detail?: { sessionId: string; state: ReviewPanelState; replay?: ReplayViewState | null } | null;
  select?: (id: string) => void;
  submit?: ReviewSubmit;
  refresh?: () => void | Promise<void>;
}

function SelectedReview({
  view,
  replay,
  submit,
  refresh,
}: {
  view: ReviewView;
  replay: ReplayViewState | null;
  submit?: ReviewSubmit;
  refresh?: () => void | Promise<void>;
}) {
  const [tab, setTab] = useState('review');
  const [lost, setLost] = useState<'denied' | 'deleted' | null>(null);
  if (lost) return <p role="alert">Session review: {lost}. Replay and review content cleared.</p>;
  const key = reviewIdentity(view);
  // Keep the editor at a stable position while tabs change so an unsaved draft
  // survives looking at MotionMirror. Hidden form is inaccessible; replay alone
  // unmounts on leaving its tab, cancelling its clock. Source/access changes above
  // unmount the whole selection and discard its sensitive in-memory state.
  const content = (
    <>
      <div hidden={tab !== 'review'}>
        <ReviewPanel
          state={{ kind: 'ready', view }}
          submit={submit}
          refresh={refresh}
          onAccessLost={setLost}
        />
      </div>
      {tab === 'replay' && (
        <ReplayWorkspace
          selectedSourceKey={
            replay?.binding &&
            replay.binding.session_id === view.sessionId &&
            replay.binding.analysis_id === view.analysisId &&
            replay.binding.reference_revision === view.referenceRevision
              ? replay.sourceKey
              : key
          }
          state={replay}
        />
      )}
    </>
  );
  return (
    <div className="rv-review-selection">
      <Tabs
        label="Saved session details"
        value={tab}
        onChange={setTab}
        items={[
          {
            id: 'review',
            label: 'Feedback and review',
            content,
          },
          {
            id: 'replay',
            label: 'MotionMirror',
            content,
          },
        ]}
      />
    </div>
  );
}

/** P1 supplies authorised saved-session snapshots. No fetch, fake identity or auth bypass. */
export function ReviewQueuePanel({
  queue = { kind: 'empty' },
  selectedSessionId = null,
  detail = null,
  select,
  submit,
  refresh,
}: ReviewQueuePanelProps) {
  if (queue.kind === 'empty')
    return (
      <EmptyState
        icon={<MessageSquareText />}
        title="No saved sessions available"
        description="Saved sessions available for review will appear here."
      />
    );
  if (queue.kind !== 'ready')
    return <p role={queue.kind === 'loading' ? 'status' : 'alert'}>Session queue: {queue.kind}.</p>;
  if (
    !Array.isArray(queue.sessions) ||
    queue.sessions.some(
      (session) =>
        !session ||
        typeof session.id !== 'string' ||
        !session.id.trim() ||
        typeof session.analysisId !== 'string' ||
        !session.analysisId.trim() ||
        typeof session.label !== 'string' ||
        session.saved !== true ||
        !Number.isSafeInteger(session.referenceRevision) ||
        session.referenceRevision < 1,
    ) ||
    new Set(queue.sessions.map((s) => s.id)).size !== queue.sessions.length
  ) {
    return <p role="alert">Session queue unavailable: invalid payload.</p>;
  }
  const selected = queue.sessions.find((session) => session.id === selectedSessionId);
  let content;
  if (!selected) content = <p role="status">Choose an assigned saved session.</p>;
  else if (!detail || detail.sessionId !== selected.id)
    content = <p role="status">Loading selected session review…</p>;
  else if (detail.state.kind !== 'ready') content = <ReviewPanel state={detail.state} />;
  else {
    const view = detail.state.view;
    if (
      !validReviewView(view) ||
      view.sessionId !== selected.id ||
      view.analysisId !== selected.analysisId ||
      view.referenceRevision !== selected.referenceRevision
    )
      content = <p role="alert">Session review unavailable: mismatched analysis or reference revision.</p>;
    else
      content = (
        <SelectedReview
          key={reviewIdentity(view)}
          view={view}
          replay={detail.replay ?? null}
          submit={submit}
          refresh={refresh}
        />
      );
  }
  return (
    <section className="rv-review-queue" aria-label="Session review workspace">
      <SessionReviewQueue
        sessions={queue.sessions}
        selectedId={selectedSessionId}
        select={(id) => select?.(id)}
      />
      {content}
    </section>
  );
}
