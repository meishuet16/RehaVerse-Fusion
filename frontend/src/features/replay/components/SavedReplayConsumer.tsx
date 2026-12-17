import { useEffect, useMemo, useSyncExternalStore } from 'react';
import { Button } from '../../../shared/components';
import { LatestReplayRequest } from '../lib/latestReplayRequest';
import type { LoadFailure } from '../lib/latestReplayRequest';
import { savedReplayKey, validSavedSelection, validSavedSnapshot } from '../lib/savedReplaySnapshot';
import type { SavedReplaySelection, SavedReplaySnapshot } from '../lib/savedReplaySnapshot';
import { ReplayWorkspace } from './ReplayWorkspace';

/** Provider results are decoded P4 presentation snapshots, never raw wire data. */
export type SavedReplayProvider = (sessionId: string, signal: AbortSignal) => Promise<unknown>;
const failureText: Record<LoadFailure, string> = {
  unauthenticated: 'Sign-in required. Replay is unavailable.',
  denied: 'Permission denied. Replay is unavailable.',
  not_found: 'Replay resource unavailable. It may be missing or inaccessible.',
  deleted: 'Session deleted. Replay content cleared.',
  conflict: 'Saved replay revision changed. Refresh the selected session before retrying.',
  network: 'Replay could not be loaded. Try again.',
  malformed: 'Replay unavailable: invalid saved payload.',
  invalid_input: 'The requested replay is invalid. Check the selected session.',
  service_unavailable: 'Replay service is unavailable. Try again later.',
  analysis_unavailable: 'Analysis is incomplete or could not be assessed. Replay is unavailable.',
};
export function ReplayRequestFailure({ failure, retry }: { failure?: LoadFailure; retry: () => void }) {
  return (
    <>
      <p role="alert">{failureText[failure ?? 'malformed']}</p>
      <Button onClick={retry}>Retry replay</Button>
    </>
  );
}
function selectedFromKey(key: string): SavedReplaySelection {
  // Key is locally generated from validated props, never parsed from a URL.
  const [sessionId, analysisId, referenceId, referenceRevision] = JSON.parse(key);
  return { sessionId, analysisId, referenceId, referenceRevision };
}
export function SavedReplayConsumer({
  selection,
  provider,
}: {
  selection: SavedReplaySelection | null;
  provider: SavedReplayProvider;
}) {
  const valid = selection !== null && validSavedSelection(selection);
  const key = valid ? savedReplayKey(selection) : '';
  const request = useMemo(
    () =>
      new LatestReplayRequest<SavedReplaySnapshot>(
        (id, signal) => provider(selectedFromKey(id).sessionId, signal),
        (value, id): value is SavedReplaySnapshot =>
          validSavedSnapshot(value, selectedFromKey(id)) &&
          (value.view.status === 'rejected' ||
            value.view.status === 'unavailable' ||
            ((value.view.status === 'ready' || value.view.status === 'incomplete') &&
              value.view.input.provenance === 'APPROVED_INPUT')),
      ),
    [provider],
  );
  const state = useSyncExternalStore(request.subscribe, request.getSnapshot, request.getSnapshot);
  useEffect(() => {
    void request.select(key);
    return () => request.clear();
  }, [key, request]);
  if (!selection) return <p role="status">No session selected.</p>;
  if (!valid) return <p role="alert">Replay unavailable: invalid selected session.</p>;
  if (request.currentId !== key || state.status === 'loading' || state.status === 'empty')
    return <p role="status">Loading saved replay…</p>;
  if (state.status === 'error' || !state.data)
    return <ReplayRequestFailure failure={state.failure} retry={() => void request.select(key)} />;
  return <ReplayWorkspace selectedSourceKey={key} state={state.data.view} />;
}
