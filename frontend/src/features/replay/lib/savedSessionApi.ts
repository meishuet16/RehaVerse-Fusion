import { apiGetEnvelope } from '../../../shared/services/apiClient';
import { createSharedReplayProvider } from './sharedReplayProvider';
import type { DisplayProjection } from './sharedAnalysisAdapter';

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
