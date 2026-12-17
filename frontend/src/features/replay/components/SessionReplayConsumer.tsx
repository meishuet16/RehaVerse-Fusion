import { useEffect, useMemo, useSyncExternalStore } from 'react';
import { LatestReplayRequest } from '../lib/latestReplayRequest';
import { validSessionRouteId } from '../lib/motionMirrorRoute';
import { savedReplayKey, validSavedSnapshot } from '../lib/savedReplaySnapshot';
import type { SavedReplaySelection, SavedReplaySnapshot } from '../lib/savedReplaySnapshot';
import { ReplayRequestFailure } from './SavedReplayConsumer';
import type { SavedReplayProvider } from './SavedReplayConsumer';
import { ReplayWorkspace } from './ReplayWorkspace';

/** The injected provider must resolve the authorised session and its exact saved
 * analysis/reference revision. Its private presentation snapshot is not a wire DTO.
 */
function validSessionSnapshot(value: unknown, sessionId: string): value is SavedReplaySnapshot {
  if (!value || typeof value !== 'object' || !validSessionRouteId(sessionId)) return false;
  const selection = value as SavedReplaySelection;
  if (selection.sessionId !== sessionId || !validSavedSnapshot(value, selection)) return false;
  const view = (value as SavedReplaySnapshot).view;
  return (
    view.status === 'rejected' ||
    view.status === 'unavailable' ||
    ((view.status === 'ready' || view.status === 'incomplete') && view.input.provenance === 'APPROVED_INPUT')
  );
}

export function SessionReplayConsumer({
  sessionId,
  provider,
}: {
  sessionId: string;
  provider: SavedReplayProvider;
}) {
  const valid = validSessionRouteId(sessionId);
  const request = useMemo(
    () => new LatestReplayRequest<SavedReplaySnapshot>(provider, validSessionSnapshot),
    [provider],
  );
  const state = useSyncExternalStore(request.subscribe, request.getSnapshot, request.getSnapshot);
  useEffect(() => {
    if (valid) void request.select(sessionId);
    return () => request.clear();
  }, [sessionId, valid, request]);

  if (!valid) return <p role="alert">Replay unavailable: invalid session identifier.</p>;
  if (request.currentId !== sessionId || state.status === 'empty' || state.status === 'loading')
    return <p role="status">Loading saved replay…</p>;
  if (state.status === 'error' || !state.data)
    return <ReplayRequestFailure failure={state.failure} retry={() => void request.select(sessionId)} />;
  return <ReplayWorkspace selectedSourceKey={savedReplayKey(state.data)} state={state.data.view} />;
}
