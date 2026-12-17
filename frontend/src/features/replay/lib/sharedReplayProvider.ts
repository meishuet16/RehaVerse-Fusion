import type { SavedReplayProvider } from '../components/SavedReplayConsumer';
import { adaptSharedReplay } from './sharedAnalysisAdapter';
import type { DisplayProjection } from './sharedAnalysisAdapter';
import { isSharedSessionResponseV1 } from './sharedAnalysisSchema';
import { ReplayLoadFailure } from './latestReplayRequest';
import { validSessionRouteId } from './motionMirrorRoute';

/** In-process integration hooks. P1 supplies authenticated loaders using the
 * agreed transport. Each resource must be authorised independently.
 */
export interface SharedReplayLoaders {
  session: (id: string, signal: AbortSignal) => Promise<unknown>;
  replay: (id: string, signal: AbortSignal) => Promise<unknown>;
  authorisedReview?: (id: string, signal: AbortSignal) => Promise<unknown>;
}

export function createSharedReplayProvider(
  loaders: SharedReplayLoaders,
  projection?: DisplayProjection,
): SavedReplayProvider {
  return async (id, signal) => {
    if (!validSessionRouteId(id)) throw new ReplayLoadFailure('malformed');
    signal.throwIfAborted();
    const session = await loaders.session(id, signal);
    signal.throwIfAborted();
    if (
      !session ||
      typeof session !== 'object' ||
      !('data' in session) ||
      !('request_id' in session) ||
      Object.keys(session).some((key) => key !== 'data' && key !== 'request_id') ||
      !(session.request_id === null || typeof session.request_id === 'string') ||
      !isSharedSessionResponseV1(session)
    )
      throw new ReplayLoadFailure('malformed');
    const view = session.data;
    if (
      view.binding.session_id !== id ||
      !Number.isFinite(Date.parse(view.created_at)) ||
      !/T.*(Z|[+-]\d\d:\d\d)$/.test(view.created_at) ||
      !Number.isSafeInteger(view.binding.reference_revision)
    )
      throw new ReplayLoadFailure('malformed');
    if (view.status === 'UNASSESSABLE' || view.status === 'ANALYSIS_INCOMPLETE')
      throw new ReplayLoadFailure('analysis_unavailable');
    const replay = await loaders.replay(id, signal);
    signal.throwIfAborted();
    const review = loaders.authorisedReview ? await loaders.authorisedReview(id, signal) : undefined;
    signal.throwIfAborted();
    return adaptSharedReplay(replay, view.binding, projection, review);
  };
}
