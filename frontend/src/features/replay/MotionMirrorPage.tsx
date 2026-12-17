import { ArrowRight } from 'lucide-react';
import { useParams, useSearchParams } from 'react-router-dom';
import { paths } from '../../app/routes/navigation';
import { ButtonLink, Notice, PageHeader } from '../../shared/components';
import { SessionReplayConsumer } from './components/SessionReplayConsumer';
import type { SavedReplayProvider } from './components/SavedReplayConsumer';
import { motionMirrorSelection } from './lib/motionMirrorRoute';

/** Session-specific presentation. P1 supplies the authenticated provider when
 * the shared route and session retrieval integration are ready.
 */
export function MotionMirrorSessionPage({
  selection,
  provider,
}: {
  selection: ReturnType<typeof motionMirrorSelection>;
  provider?: SavedReplayProvider;
}) {
  return (
    <>
      <PageHeader
        eyebrow="Replay"
        title="MotionMirror"
        description="Compare a saved movement with its reference, side by side."
        actions={
          <ButtonLink to={paths.sessions} variant="secondary" trailingIcon={<ArrowRight />}>
            Choose a session
          </ButtonLink>
        }
      />
      {selection.kind === 'invalid' ? (
        <p role="alert">Replay unavailable: invalid or conflicting session identifier.</p>
      ) : selection.kind === 'missing' ? (
        <Notice title="No session selected" tone="neutral">
          Choose a saved session to view its replay.
        </Notice>
      ) : provider ? (
        <SessionReplayConsumer sessionId={selection.sessionId} provider={provider} />
      ) : (
        <p role="status">Saved replay is unavailable until session retrieval is connected.</p>
      )}
      <Notice title="How to read MotionMirror" tone="neutral">
        The reference uses a solid line and the attempt a dashed line. Differences are estimates from webcam
        tracking, not clinical measurements.
      </Notice>
    </>
  );
}

/** Supports the existing query route and the proposed P1 path parameter. */
export default function MotionMirrorPage({ provider }: { provider?: SavedReplayProvider }) {
  const { sessionId } = useParams<{ sessionId: string }>();
  const [params] = useSearchParams();
  const selection = motionMirrorSelection(sessionId, params.getAll('sessionId'));
  return <MotionMirrorSessionPage selection={selection} provider={provider} />;
}
