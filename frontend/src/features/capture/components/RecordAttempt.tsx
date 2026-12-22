import { RotateCcw, Save, Trash2 } from 'lucide-react';
import { useEffect, useMemo, useRef, useState } from 'react';
import { Button, ErrorMessage, Notice } from '../../../shared/components';
import { ApiError } from '../../../shared/services/apiClient';
import { revokeConsent } from '../../../shared/services/sessions';
import type { CameraMetadata, ExerciseId, PoseFrame } from '../../../shared/types/contracts';
import type { ApprovedReference } from '../../auth';
import type { CameraTrackingState } from '../../perception';
import type { useFrameRecorder } from '../useFrameRecorder';
import { useAttemptSession } from '../useAttemptSession';
import { AttemptTooLongError } from '../lib/attemptSequence';
import { checkCaptureProfile, describeProfileProblems, type ReferenceProfile } from '../lib/captureProfile';
import { CompletedAnalysisReplayAction } from './CompletedAnalysisReplayAction';
import { RecordControl } from './RecordControl';

interface RecordAttemptProps {
  recorder: ReturnType<typeof useFrameRecorder>;
  cameraState: CameraTrackingState;
  exerciseId: ExerciseId | null;
  reference: ApprovedReference | null;
  /** The chosen reference revision's capture profile; `settled` is false while it is still loading. */
  referenceProfile: { settled: boolean; profile: ReferenceProfile | null };
  /** What the live camera reports; null while it is off or has not reported yet. */
  cameraMetadata: CameraMetadata | null;
  /** Exercise, a still-valid approved reference and the privacy notice are all done. */
  ready: boolean;
  missing: string[];
}

/** A failed analyse can be tried again only if the failure is the network or the server, not the data. */
function canRetry(error: unknown): boolean {
  if (error instanceof AttemptTooLongError) return false;
  if (!(error instanceof ApiError)) return false;
  return (
    error.code !== 'ABANDONED' &&
    (error.status === 0 || error.status === 408 || error.status === 429 || error.status >= 500)
  );
}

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
  referenceProfile,
  cameraMetadata,
  ready,
  missing,
}: RecordAttemptProps) {
  const { state, submit, save, discard, retake } = useAttemptSession();
  const lastFrames = useRef<PoseFrame[]>([]);
  const [withdrawn, setWithdrawn] = useState(false);
  const [withdrawError, setWithdrawError] = useState(false);
  const { discard: discardRecording } = recorder;

  // The attempt's versions are what the live camera reports. They are checked against the exact
  // reference revision and never copied from it, so an incompatible capture is refused here.
  const profileCheck = useMemo(
    () => checkCaptureProfile(cameraMetadata, referenceProfile.profile),
    [cameraMetadata, referenceProfile.profile],
  );
  const versions = profileCheck.ok ? profileCheck.versions : null;

  // Losing the camera, the prerequisites or the profile mid-recording makes the recording unusable.
  const recording = recorder.status === 'recording';
  useEffect(() => {
    if (recording && (cameraState !== 'tracking' || !ready || !profileCheck.ok)) discardRecording();
  }, [recording, cameraState, ready, profileCheck.ok, discardRecording]);

  // Leaving the Record step drops a recording in progress, so late frames cannot submit it.
  useEffect(() => discardRecording, [discardRecording]);

  const send = (frames: PoseFrame[]) => {
    if (!ready || !reference || !exerciseId || versions === null) return;
    lastFrames.current = frames;
    void submit({
      referenceId: reference.id,
      referenceRevision: reference.revision,
      exerciseId,
      frames,
      versions,
    });
  };

  // The auto-stop callback is created when recording starts; it must call the latest `send`.
  const latestSend = useRef(send);
  useEffect(() => {
    latestSend.current = send;
  });

  const withdraw = async () => {
    const id = state.session?.binding.session_id;
    if (!id) return;
    setWithdrawError(false);
    try {
      await revokeConsent(id);
      setWithdrawn(true);
    } catch {
      setWithdrawError(true);
    }
  };

  const startOver = () => {
    setWithdrawn(false);
    setWithdrawError(false);
    lastFrames.current = [];
    recorder.discard();
    void retake();
  };

  const { phase, session, error, failedDuring } = state;
  const busy = phase === 'submitting' || phase === 'saving' || phase === 'deleting';
  const attemptOpen = phase !== 'idle';

  const blockedReason =
    cameraState !== 'tracking'
      ? 'Turn the camera on and wait for tracking before you record.'
      : !referenceProfile.settled
        ? 'Loading the reference…'
        : referenceProfile.profile === null
          ? 'The reference could not be loaded. Go back and choose it again.'
          : !profileCheck.ok
            ? describeProfileProblems(profileCheck.problems)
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
        onStart={() => recorder.start((frames) => latestSend.current(frames))}
        onStop={() => send(recorder.stop())}
      />

      {phase === 'submitting' && (
        <Notice title="Analysing your attempt…" tone="neutral">
          Checking tracking quality, then comparing with the reference.
        </Notice>
      )}

      {phase === 'analysed' && (
        <Notice title="Analysis ready. Not saved yet.">
          Save it to keep it in your history, or delete it. No video was stored. Saving also lets your
          assigned supervisor replay and review this attempt; you can withdraw that afterwards.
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

      {phase === 'saved' && (
        <Notice title="Saved">
          {withdrawn
            ? 'Your attempt is in your history. Replay and supervisor review are closed.'
            : 'Your attempt is in your history. Your supervisor can replay and review it.'}
        </Notice>
      )}
      {phase === 'saved' && withdrawError && (
        <ErrorMessage title="We couldn't withdraw access">Please try again.</ErrorMessage>
      )}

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
            failedDuring === 'submit' && !canRetry(error) ? (
              // The data itself was rejected, so sending the same frames again cannot work.
              <Button size="sm" leadingIcon={<RotateCcw />} onClick={startOver}>
                Discard and record again
              </Button>
            ) : (
              <>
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
                {failedDuring === 'submit' && (
                  <Button size="sm" variant="secondary" leadingIcon={<Trash2 />} onClick={startOver}>
                    Discard and record again
                  </Button>
                )}
              </>
            )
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
            <Button variant="primary" leadingIcon={<RotateCcw />} onClick={startOver}>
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
        {phase === 'saved' && !withdrawn && (
          <Button variant="secondary" onClick={() => void withdraw()}>
            Withdraw replay and review access
          </Button>
        )}
        {(phase === 'saved' || phase === 'deleted') && (
          <Button variant="secondary" leadingIcon={<RotateCcw />} onClick={startOver}>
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
