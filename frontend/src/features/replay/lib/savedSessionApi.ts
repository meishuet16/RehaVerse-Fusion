import type { SessionView } from '../../../../../contracts/shared/v1/shared';
import { ApiError, apiGetEnvelope } from '../../../shared/services/apiClient';
import { isSharedSessionListResponseV1 } from './sharedAnalysisSchema';
import { validSessionRouteId } from './motionMirrorRoute';
import { createSharedReplayProvider } from './sharedReplayProvider';
import type { DisplayProjection } from './sharedAnalysisAdapter';

/** Read the authorized shared session list without inferring review status. */
export async function loadSavedSessions(signal: AbortSignal): Promise<SessionView[]> {
  const response = await apiGetEnvelope<unknown>('/sessions', { signal });
  if (
    !isSharedSessionListResponseV1(response) ||
    response.data.some(
      (session) =>
        !validSessionRouteId(session.binding.session_id) ||
        !/T.*(Z|[+-]\d\d:\d\d)$/.test(session.created_at) ||
        !Number.isFinite(Date.parse(session.created_at)),
    ) ||
    new Set(response.data.map((session) => session.binding.session_id)).size !== response.data.length
  )
    throw new ApiError(502, 'INVALID_RESPONSE', 'Session data is unavailable.', null);
  return response.data.filter((session) => session.status === 'SAVED');
}

/** The confirmed endpoints use the shared API client and its authentication
 * configuration. Projection remains unavailable until P1/P3 supply it.
 */
export function createSavedSessionApiProvider(projection?: DisplayProjection) {
  const path = (id: string) => '/sessions/' + encodeURIComponent(id);
  return createSharedReplayProvider(
    {
      session: (id, signal) => apiGetEnvelope<unknown>(path(id), { signal }),
      replay: (id, signal) => apiGetEnvelope<unknown>(path(id) + '/replay', { signal }),
    },
    projection,
  );
}
