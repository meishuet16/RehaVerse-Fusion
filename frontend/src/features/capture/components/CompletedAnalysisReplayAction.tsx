import { Button } from '../../../shared/components';
import { MotionMirrorAction } from '../../replay';

/** Supply the ID returned by a successful save of the completed analysis. */
export function CompletedAnalysisReplayAction({ savedSessionId }: { savedSessionId?: string | null }) {
  if (!savedSessionId) return <Button disabled>View MotionMirror</Button>;
  return <MotionMirrorAction sessionId={savedSessionId} />;
}
