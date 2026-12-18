import { RotateCcw, Save, Trash2 } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { Button, ErrorMessage, Notice } from '../../../shared/components';
import { fetchReferenceRevision } from '../../../shared/services/references';
import type { ExerciseId, PoseFrame } from '../../../shared/types/contracts';
import type { ApprovedReference } from '../../auth';
import type { CameraTrackingState } from '../../perception';
import type { useFrameRecorder } from '../useFrameRecorder';
import { useAttemptSession } from '../useAttemptSession';
import type { SequenceVersions } from '../lib/attemptSequence';
import { CompletedAnalysisReplayAction } from './CompletedAnalysisReplayAction';
import { RecordControl } from './RecordControl';

interface RecordAttemptProps {
  recorder: ReturnType<typeof useFrameRecorder>;
  cameraState: CameraTrackingState;
  exerciseId: ExerciseId | null;
  reference: ApprovedReference | null;
  /** Exercise, a still-valid approved reference and the privacy notice are all done. */
  ready: boolean;
  missing: string[];
}

/** Versions read from one exact reference revision; `versions` is null if that read failed. */
type VersionsState = { key: string; versions: SequenceVersions | null };

/**
 * Record step: turns the frames CameraStage produces into one attempt, sends it to the server for
 * analysis, and lets the trainee save or delete it. The server decides whether the attempt is
 * assessable; nothing here scores the movement.
 */
export function RecordAttempt({
  recorder,
  cameraState,
  exerciseId,
  reference,
  ready,
  missing,
}: RecordAttemptProps) {
  const { state, submit, save, discard, reset } = useAttemptSession();
  const [loaded, setLoaded] = useState<VersionsState | null>(null);
  const lastFrames = useRef<PoseFrame[]>([]);
  const referenceKey = reference ? `${reference.id}@${reference.revision}` : null;
  const referenceId = reference?.id ?? null;
  const referenceRevision = reference?.revision ?? null;

  // The attempt must share pipeline, framing and coordinate versions with the exact reference
  // revision it is compared against, so read them from that revision.
  useEffect(() => {
    if (!ready || referenceId === null || referenceRevision === null) return;
    const abort = new AbortController();
    const key = `${referenceId}@${referenceRevision}`;
    fetchReferenceRevision(referenceId, referenceRevision, abort.signal)
      .then((view) => {
        if (!view.sequence) throw new Error('Reference has no sequence');
        const { pipeline_version, framing_revision, coordinate_version } = view.sequence;
        setLoaded({ key, versions: { pipeline_version, framing_revision, coordinate_version } });
      })
      .catch(() => {
        if (!abort.signal.aborted) setLoaded({ key, versions: null });
      });
    return () => abort.abort();
  }, [ready, referenceId, referenceRevision]);

  // Fail closed: versions only count for the reference that is selected now.
  const current = loaded !== null && loaded.key === referenceKey ? loaded : null;
  const versions = current?.versions ?? null;

  // Losing the camera mid-recording makes the recording unusable: drop it rather than send a gap.
  useEffect(() => {
    if (recorder.status === 'recording' && cameraState !== 'tracking') recorder.discard();
  }, [cameraState, recorder]);

  const send = (frames: PoseFrame[]) => {
    if (!reference || !exerciseId || versions === null) return;
    lastFrames.current = frames;
    void submit({
      referenceId: reference.id,
      referenceRevision: reference.revision,
      exerciseId,
      frames,
      versions,
    });
  };

  const retake = () => {
    lastFrames.current = [];
    recorder.discard();
    reset();
  };

  const { phase, session, error, failedDuring } = state;
  const busy = phase === 'submitting' || phase === 'saving' || phase === 'deleting';
  const attemptOpen = phase !== 'idle';

  const blockedReason =
    cameraState !== 'tracking'
      ? 'Turn the camera on and wait for tracking before you record.'
      : current === null
        ? 'Loading the reference…'
        : versions === null
          ? 'The reference could not be loaded. Go back and choose it again.'
          : attemptOpen
            ? 'Finish or delete the current attempt first.'
            : null;

  return (
    <>
      <RecordControl
        ready={ready}
        missing={missing}
        recording={recorder.status === 'recording'}
        seconds={recorder.seconds}
        blockedReason={blockedReason}
        onStart={() => recorder.start(send)}
        onStop={() => send(recorder.stop())}
      />

      {phase === 'submitting' && (
        <Notice title="Analysing your attempt…" tone="neutral">
          Checking tracking quality, then comparing with the reference.
        </Notice>
      )}

      {phase === 'analysed' && (
        <Notice title="Analysis ready. Not saved yet.">
          Save it to keep it in your history, or delete it. No video was stored.
        </Notice>
      )}

      {phase === 'not_saveable' && (
        <Notice
          title={
            session?.status === 'UNASSESSABLE'
              ? 'This attempt could not be assessed'
              : 'The analysis is incomplete'
          }
        >
          {session?.status === 'UNASSESSABLE'
            ? 'Too much of the movement was not tracked well enough, so nothing was scored. Check your position and lighting, then record again.'
            : 'Some information was missing, so this attempt cannot be saved. Record again.'}
        </Notice>
      )}

      {phase === 'saved' && <Notice title="Saved">Your attempt is in your history.</Notice>}

      {phase === 'deleted' && (
        <Notice title="Attempt deleted">The attempt and its analysis were removed.</Notice>
      )}

      {phase === 'failed' && (
        <ErrorMessage
          title={
            failedDuring === 'save'
              ? "We couldn't save the attempt"
              : failedDuring === 'delete'
                ? "We couldn't delete the attempt"
                : "We couldn't analyse the attempt"
          }
          action={
            <Button
              size="sm"
              leadingIcon={<RotateCcw />}
              onClick={() =>
                failedDuring === 'save'
                  ? void save()
                  : failedDuring === 'delete'
                    ? void discard()
                    : send(lastFrames.current)
              }
            >
              Try again
            </Button>
          }
        >
          {error?.message ?? 'Please try again.'}
        </ErrorMessage>
      )}

      <div className="rv-attempt__actions">
        {phase === 'analysed' && (
          <>
            <Button variant="primary" leadingIcon={<Save />} disabled={busy} onClick={() => void save()}>
              Save attempt
            </Button>
            <Button
              variant="secondary"
              leadingIcon={<Trash2 />}
              disabled={busy}
              onClick={() => void discard()}
            >
              Delete attempt
            </Button>
          </>
        )}
        {phase === 'not_saveable' && (
          <>
            <Button variant="primary" leadingIcon={<RotateCcw />} onClick={retake}>
              Record again
            </Button>
            <Button
              variant="secondary"
              leadingIcon={<Trash2 />}
              disabled={busy}
              onClick={() => void discard()}
            >
              Delete attempt
            </Button>
          </>
        )}
        {(phase === 'saved' || phase === 'deleted') && (
          <Button variant="secondary" leadingIcon={<RotateCcw />} onClick={retake}>
            Record another
          </Button>
        )}
        <CompletedAnalysisReplayAction
          savedSessionId={phase === 'saved' ? (session?.binding.session_id ?? null) : null}
        />
      </div>
    </>
  );
}
