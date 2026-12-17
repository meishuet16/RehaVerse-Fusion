import { useCallback, useRef, useState } from 'react';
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
        }
        const session = await analyseSession(sessionId.current, {
          reference_id: input.referenceId,
          reference_revision: input.referenceRevision,
          exercise_id: input.exerciseId,
          attempt,
          idempotency_key: keys.current.analyse,
        });
        saveable.current = session.status === 'ANALYSED';
        return { phase: saveable.current ? 'analysed' : 'not_saveable', session };
      }),
    [guarded],
  );

  const save = useCallback(
    () =>
      guarded('saving', 'save', async () => {
        if (!sessionId.current || !saveable.current) {
          throw new ApiError(0, 'NOT_SAVEABLE', 'Only a fully analysed attempt can be saved.', null);
        }
        return { phase: 'saved', session: await saveSession(sessionId.current) };
      }),
    [guarded],
  );

  const discard = useCallback(
    () =>
      guarded('deleting', 'delete', async () => {
        if (sessionId.current) await deleteSession(sessionId.current);
        sessionId.current = null;
        saveable.current = false;
        keys.current = { create: crypto.randomUUID(), analyse: crypto.randomUUID() };
        return { phase: 'deleted', session: null };
      }),
    [guarded],
  );

  /** Starts a fresh attempt (retake). Does not delete the previous session on the server. */
  const reset = useCallback(() => {
    if (busy.current) return;
    sessionId.current = null;
    saveable.current = false;
    keys.current = { create: crypto.randomUUID(), analyse: crypto.randomUUID() };
    setState(IDLE);
  }, []);

  return { state, submit, save, discard, reset };
}
