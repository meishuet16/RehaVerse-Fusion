import { ArrowLeft, ArrowRight, ClipboardCheck, Video } from 'lucide-react';
import { useState } from 'react';
import { Button, Card, EmptyState, PageHeader } from '../../shared/components';
import { CameraStage } from '../perception';
import { ExerciseOptions } from './components/ExerciseOptions';
import { InfoTip } from './components/InfoTip';
import { StepRail, type RailStep } from './components/StepRail';
import './ExercisesPage.css';

const LAST_STEP = 3;

/**
 * Approved references for the chosen exercise. The reference API is not connected yet, so none are
 * available and recording stays locked, as the requirements demand.
 */
const approvedReferences: { id: string; name: string; version: string; source: string }[] = [];

export default function ExercisesPage() {
  const [step, setStep] = useState(0);
  const [exerciseId, setExerciseId] = useState<string | null>(null);
  const [referenceId] = useState<string | null>(null);
  const [privacyAck, setPrivacyAck] = useState(false);

  const hasReference = referenceId !== null;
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
        <StepRail steps={steps} current={step} onSelect={setStep} />

        <Card className="rv-capture__pane">
          {step === 0 && (
            <section aria-labelledby="capture-title">
              <h2 id="capture-title" className="rv-capture__title">
                Choose an exercise
                <InfoTip label="exercises">Only these two exercises are supported.</InfoTip>
              </h2>
              <ExerciseOptions selectedId={exerciseId} onSelect={setExerciseId} />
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
              ) : approvedReferences.length === 0 ? (
                <EmptyState
                  compact
                  icon={<ClipboardCheck />}
                  title="No approved reference yet"
                  description="Ask a supervisor to approve one."
                />
              ) : null}
            </section>
          )}

          {step === 2 && (
            <section aria-labelledby="capture-title">
              <h2 id="capture-title" className="rv-capture__title">
                Set up your camera
                <InfoTip label="camera setup">
                  Stand so your upper body is visible. The camera view is temporary and no video is saved.
                </InfoTip>
              </h2>
              <CameraStage idleTitle="Camera is off" idleDescription="Turn it on to check your position." />
              <label className="rv-capture__consent">
                <input
                  type="checkbox"
                  checked={privacyAck}
                  onChange={(event) => setPrivacyAck(event.target.checked)}
                />
                <span>I understand no video is saved.</span>
              </label>
            </section>
          )}

          {step === 3 && (
            <section aria-labelledby="capture-title">
              <h2 id="capture-title" className="rv-capture__title">
                Record
                <InfoTip label="recording">Do the movement slowly, then press stop.</InfoTip>
              </h2>
              <div className="rv-capture__record">
                <Button
                  variant="primary"
                  leadingIcon={<Video />}
                  disabled={!canRecord}
                  aria-describedby="record-hint"
                >
                  Start recording
                </Button>
                <p id="record-hint" className="rv-capture__hint">
                  {canRecord ? 'Ready when you are.' : `Still needed: ${missing.join(', ')}.`}
                </p>
              </div>
            </section>
          )}

          <footer className="rv-capture__footer">
            {step > 0 ? (
              <Button variant="secondary" leadingIcon={<ArrowLeft />} onClick={() => setStep(step - 1)}>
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
                onClick={() => setStep(step + 1)}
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
