import { ArrowLeft, ArrowRight, ClipboardCheck } from 'lucide-react';
import { useCallback, useState } from 'react';
import { Button, Card, EmptyState, PageHeader } from '../../shared/components';
import type { CameraMetadata, ExerciseId } from '../../shared/types/contracts';
import type { ApprovedReference } from '../auth';
import { CameraStage, type CameraTrackingState } from '../perception';
import { ExerciseOptions } from './components/ExerciseOptions';
import { InfoTip } from './components/InfoTip';
import { RecordAttempt } from './components/RecordAttempt';
import { ReferenceStep } from './components/ReferenceStep';
import { StepRail, type RailStep } from './components/StepRail';
import { useFrameRecorder } from './useFrameRecorder';
import { useReferenceProfile } from './useReferenceProfile';
import './ExercisesPage.css';

const LAST_STEP = 3;

export default function ExercisesPage() {
  const [step, setStep] = useState(0);
  const [exerciseId, setExerciseId] = useState<string | null>(null);
  // Reference id AND revision: an attempt must be compared with the exact revision chosen.
  const [reference, setReference] = useState<ApprovedReference | null>(null);
  // Set by ReferenceStep once the choice is re-confirmed by a fresh GET /references on this visit.
  const [referenceValid, setReferenceValid] = useState(false);
  const [privacyAck, setPrivacyAck] = useState(false);
  const [cameraState, setCameraState] = useState<CameraTrackingState>('idle');
  // What the live camera reports about itself. Cleared whenever the camera is not running.
  const [cameraMetadata, setCameraMetadata] = useState<CameraMetadata | null>(null);
  const recorder = useFrameRecorder();

  const hasReference = reference !== null && referenceValid;
  const referenceProfile = useReferenceProfile(reference, hasReference);

  const onTrackingStateChange = useCallback((next: CameraTrackingState) => {
    setCameraState(next);
    if (next === 'idle' || next === 'error') setCameraMetadata(null);
  }, []);

  // CameraStage releases the camera when it unmounts without telling us, so reset what we track
  // whenever the trainee leaves the camera steps.
  const goTo = (next: number) => {
    if (next < 2) {
      setCameraState('idle');
      setCameraMetadata(null);
    }
    setStep(next);
  };

  const canRecord = exerciseId !== null && hasReference && privacyAck;

  const steps: RailStep[] = [
    { label: 'Exercise', done: exerciseId !== null },
    { label: 'Reference', done: hasReference },
    { label: 'Camera', done: privacyAck },
    { label: 'Record', done: false },
  ];
  const canContinue = [exerciseId !== null, hasReference, privacyAck][step] ?? false;

  const missing = [
    exerciseId === null && 'an exercise',
    !hasReference && 'an approved reference',
    !privacyAck && 'the privacy notice',
  ].filter(Boolean);

  return (
    <>
      <PageHeader title="Capture" />

      <div className="rv-capture">
        <StepRail steps={steps} current={step} onSelect={goTo} />

        <Card className="rv-capture__pane">
          {step === 0 && (
            <section aria-labelledby="capture-title">
              <h2 id="capture-title" className="rv-capture__title">
                Choose an exercise
                <InfoTip label="exercises">Only these two exercises are supported.</InfoTip>
              </h2>
              <ExerciseOptions
                selectedId={exerciseId}
                onSelect={(id) => {
                  setExerciseId(id);
                  setReference(null);
                  setReferenceValid(false);
                }}
              />
            </section>
          )}

          {step === 1 && (
            <section aria-labelledby="capture-title">
              <h2 id="capture-title" className="rv-capture__title">
                Choose a reference
                <InfoTip label="references">
                  Your movement is compared with a reference approved by your supervisor.
                </InfoTip>
              </h2>
              {exerciseId === null ? (
                <EmptyState compact icon={<ClipboardCheck />} title="Choose an exercise first" />
              ) : (
                <ReferenceStep
                  key={exerciseId}
                  exerciseId={exerciseId as ExerciseId}
                  selected={reference}
                  onSelect={setReference}
                  onValidated={setReferenceValid}
                />
              )}
            </section>
          )}

          {step >= 2 && (
            // One section for both steps so CameraStage stays mounted from the camera step through
            // the record step. Leaving it would stop the stream and lose the camera lifecycle.
            <section aria-labelledby="capture-title">
              <h2 id="capture-title" className="rv-capture__title">
                {step === 2 ? 'Set up your camera' : 'Record'}
                <InfoTip label={step === 2 ? 'camera setup' : 'recording'}>
                  {step === 2
                    ? 'Stand so your upper body is visible. The camera view is temporary and no video is saved.'
                    : 'Do the movement slowly, then press stop.'}
                </InfoTip>
              </h2>
              <CameraStage
                idleTitle="Camera is off"
                idleDescription="Turn it on to check your position."
                onPoseFrame={recorder.onPoseFrame}
                framingProtocolRevision={referenceProfile.profile?.framing_revision}
                onCameraMetadata={setCameraMetadata}
                onTrackingStateChange={onTrackingStateChange}
              />
              {step === 2 ? (
                <label className="rv-capture__consent">
                  <input
                    type="checkbox"
                    checked={privacyAck}
                    onChange={(event) => setPrivacyAck(event.target.checked)}
                  />
                  <span>I understand no video is saved.</span>
                </label>
              ) : (
                <>
                  <RecordAttempt
                    recorder={recorder}
                    cameraState={cameraState}
                    exerciseId={exerciseId as ExerciseId | null}
                    reference={reference}
                    referenceProfile={referenceProfile}
                    cameraMetadata={cameraMetadata}
                    ready={canRecord}
                    missing={missing as string[]}
                  />
                  <p className="rv-capture__hint">
                    Only the body landmarks are sent for analysis. MotionMirror opens after you save.
                  </p>
                </>
              )}
            </section>
          )}

          <footer className="rv-capture__footer">
            {step > 0 ? (
              <Button variant="secondary" leadingIcon={<ArrowLeft />} onClick={() => goTo(step - 1)}>
                Back
              </Button>
            ) : (
              <span />
            )}
            {step < LAST_STEP && (
              <Button
                variant="primary"
                trailingIcon={<ArrowRight />}
                disabled={!canContinue}
                onClick={() => goTo(step + 1)}
              >
                Continue
              </Button>
            )}
          </footer>
        </Card>
      </div>
    </>
  );
}
