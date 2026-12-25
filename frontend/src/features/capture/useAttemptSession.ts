import { useCallback, useEffect, useRef, useState } from 'react';
import { ApiError } from '../../shared/services/apiClient';
import { analyseSession, createSession, deleteSession, saveSession } from '../../shared/services/sessions';
import type { SessionView } from '../../shared/services/sharedContract';
import type { ExerciseId, PoseFrame } from '../../shared/types/contracts';
import { AttemptTooLongError, buildAttemptSequence, type SequenceVersions } from './lib/attemptSequence';

export type AttemptPhase =
  | 'idle'
  | 'submitting'
  | 'analysed'
  /** The server answered, but the status is not ANALYSED (UNASSESSABLE or ANALYSIS_INCOMPLETE): nothing to save. */
  | 'not_saveable'
  | 'saving'
  | 'saved'
  | 'deleting'
  | 'deleted'
  | 'failed';

export interface AttemptState {
  phase: AttemptPhase;
  /** The latest server view. Its status says whether the attempt was assessable. */
  session: SessionView | null;
  /** Where a failure happened, so the page can offer the right retry. */
  failedDuring: 'submit' | 'save' | 'delete' | null;
  error: ApiError | AttemptTooLongError | null;
}

export interface AttemptInput {
  referenceId: string;
  referenceRevision: number;
  exerciseId: ExerciseId;
  frames: readonly PoseFrame[];
  /** Taken from the selected reference's sequence so the server finds the attempt compatible. */
  versions: SequenceVersions;
}

const IDLE: AttemptState = { phase: 'idle', session: null, failedDuring: null, error: null };

function toError(error: unknown): ApiError | AttemptTooLongError {
  if (error instanceof ApiError || error instanceof AttemptTooLongError) return error;
  return new ApiError(0, 'UNKNOWN', 'Something went wrong. Please try again.', null);
}

/**
 * Drives one recorded attempt through create session, analyse, save and delete.
 *
 * Retrying after a failure reuses the same idempotency keys and the same
 * session, so a repeated click or a network retry never creates a duplicate.
 * `reset` (for a retake) starts a new attempt with new keys.
 */
export function useAttemptSession() {
  const [state, setState] = useState<AttemptState>(IDLE);
  const busy = useRef(false);
  const keys = useRef({ create: crypto.randomUUID(), analyse: crypto.randomUUID() });
  const sessionId = useRef<string | null>(null);
  const saveable = useRef(false);
  const saved = useRef(false);
  const disposed = useRef(false);

  /** Best effort: removes a session the trainee never saved. Saved sessions are history and stay. */
  const deleteUnsaved = useCallback(() => {
    const id = sessionId.current;
    if (id && !saved.current) void deleteSession(id).catch(() => undefined);
  }, []);

  // Leaving the screen with an unsaved attempt must not leave an orphaned session on the server.
  useEffect(() => {
    disposed.current = false;
    return () => {
      disposed.current = true;
      deleteUnsaved();
    };
  }, [deleteUnsaved]);

  /** Runs `work` once at a time; a second call while one is running is ignored. */
  const guarded = useCallback(
    async (
      phase: AttemptPhase,
      failedDuring: 'submit' | 'save' | 'delete',
      work: () => Promise<Partial<AttemptState>>,
    ) => {
      if (busy.current) return;
      busy.current = true;
      setState((prev) => ({ ...prev, phase, failedDuring: null, error: null }));
      try {
        const next = await work();
        setState((prev) => ({ ...prev, ...next, failedDuring: null, error: null }));
      } catch (error) {
        setState((prev) => ({ ...prev, phase: 'failed', failedDuring, error: toError(error) }));
      } finally {
        busy.current = false;
      }
    },
    [],
  );

  const submit = useCallback(
    (input: AttemptInput) =>
      guarded('submitting', 'submit', async () => {
        const attempt = buildAttemptSequence(input.frames, input.versions);
        if (!sessionId.current) {
          const created = await createSession({
            reference_id: input.referenceId,
            reference_revision: input.referenceRevision,
            exercise_id: input.exerciseId,
            idempotency_key: keys.current.create,
          });
          sessionId.current = created.session_id;
          if (disposed.current) {
            deleteUnsaved();
            throw new ApiError(0, 'ABANDONED', 'The attempt was abandoned.', null);
          }
        }
        const session = await analyseSession(sessionId.current, {
          reference_id: input.referenceId,
          reference_revision: input.referenceRevision,
          exercise_id: input.exerciseId,
          attempt,
          idempotency_key: keys.current.analyse,
        });
        if (disposed.current) {
          deleteUnsaved();
          throw new ApiError(0, 'ABANDONED', 'The attempt was abandoned.', null);
        }
        saveable.current = session.status === 'ANALYSED';
        return { phase: saveable.current ? 'analysed' : 'not_saveable', session };
      }),
    [guarded, deleteUnsaved],
  );

  const save = useCallback(
    () =>
      guarded('saving', 'save', async () => {
        if (!sessionId.current || !saveable.current) {
          throw new ApiError(0, 'NOT_SAVEABLE', 'Only a fully analysed attempt can be saved.', null);
        }
        const result = await saveSession(sessionId.current);
        saved.current = true;
        return { phase: 'saved', session: result };
      }),
    [guarded],
  );

  const discard = useCallback(
    () =>
      guarded('deleting', 'delete', async () => {
        if (sessionId.current) await deleteSession(sessionId.current);
        sessionId.current = null;
        saveable.current = false;
        saved.current = false;
        keys.current = { create: crypto.randomUUID(), analyse: crypto.randomUUID() };
        return { phase: 'deleted', session: null };
      }),
    [guarded],
  );

  const clear = useCallback(() => {
    sessionId.current = null;
    saveable.current = false;
    saved.current = false;
    keys.current = { create: crypto.randomUUID(), analyse: crypto.randomUUID() };
    setState(IDLE);
  }, []);

  /**
   * Starts a fresh attempt (retake). An attempt that was never saved is deleted on the server first,
   * so a rejected or abandoned recording is not left behind; a saved one is history and stays.
   * If that delete fails the attempt stays open and the failure is shown, to be retried.
   */
  const retake = useCallback(async () => {
    if (busy.current) return;
    if (!sessionId.current || saved.current) {
      clear();
      return;
    }
    busy.current = true;
    setState((prev) => ({ ...prev, phase: 'deleting', failedDuring: null, error: null }));
    try {
      await deleteSession(sessionId.current);
      clear();
    } catch (error) {
      setState((prev) => ({ ...prev, phase: 'failed', failedDuring: 'delete', error: toError(error) }));
    } finally {
      busy.current = false;
    }
  }, [clear]);

  return { state, submit, save, discard, retake };
}
