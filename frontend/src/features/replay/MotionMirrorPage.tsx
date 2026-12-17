import { ArrowRight } from 'lucide-react';
import { useMemo } from 'react';
import { useParams, useSearchParams } from 'react-router-dom';
import { paths } from '../../app/routes/navigation';
import { useAuth } from '../auth';
import { ButtonLink, Notice, PageHeader } from '../../shared/components';
import { SessionReplayConsumer } from './components/SessionReplayConsumer';
import type { SavedReplayProvider } from './components/SavedReplayConsumer';
import { motionMirrorSelection } from './lib/motionMirrorRoute';
import { createSavedSessionApiProvider } from './lib/savedSessionApi';
import type { DisplayProjection } from './lib/sharedAnalysisAdapter';

const savedSessionApiProvider = createSavedSessionApiProvider();

/** Session-specific presentation. The default provider uses the shared API.
 * An approved projection is required before movement can be displayed.
 */
export function MotionMirrorSessionPage({
  selection,
  provider,
  accessKey,
}: {
  selection: ReturnType<typeof motionMirrorSelection>;
  provider?: SavedReplayProvider;
  accessKey?: string | null;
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
      ) : provider && accessKey !== null ? (
        <SessionReplayConsumer key={accessKey} sessionId={selection.sessionId} provider={provider} />
      ) : accessKey === null ? (
        <p role="alert">Sign-in required. Replay is unavailable.</p>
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
export default function MotionMirrorPage({
  provider,
  projection,
}: {
  provider?: SavedReplayProvider;
  projection?: DisplayProjection;
}) {
  const { user } = useAuth();
  const { sessionId } = useParams<{ sessionId: string }>();
  const [params] = useSearchParams();
  const selection = motionMirrorSelection(sessionId, params.getAll('sessionId'));
  const connectedProvider = useMemo(
    () => provider ?? (projection ? createSavedSessionApiProvider(projection) : savedSessionApiProvider),
    [provider, projection],
  );
  return (
    <MotionMirrorSessionPage
      selection={selection}
      provider={connectedProvider}
      accessKey={user ? JSON.stringify([user.email, user.role]) : null}
    />
  );
}
