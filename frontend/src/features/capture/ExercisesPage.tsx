import { ArrowLeft, ArrowRight, ClipboardCheck } from 'lucide-react';
import { useState } from 'react';
import { Button, Card, EmptyState, PageHeader } from '../../shared/components';
import { useAuth } from '../auth';
import { CameraStage } from '../perception';
import { CompletedAnalysisReplayAction } from './components/CompletedAnalysisReplayAction';
import { ExerciseOptions } from './components/ExerciseOptions';
import { InfoTip } from './components/InfoTip';
import { RecordControl } from './components/RecordControl';
import { ReferenceOptions } from './components/ReferenceOptions';
import { StepRail, type RailStep } from './components/StepRail';
import './ExercisesPage.css';

const LAST_STEP = 3;

export default function ExercisesPage() {
  const [step, setStep] = useState(0);
  const [exerciseId, setExerciseId] = useState<string | null>(null);
  const [referenceId, setReferenceId] = useState<string | null>(null);
  const { user } = useAuth();
  const references = (user?.approvedReferences ?? []).filter((ref) => ref.exerciseId === exerciseId);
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
              <ExerciseOptions
                selectedId={exerciseId}
                onSelect={(id) => {
                  setExerciseId(id);
                  setReferenceId(null);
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
              ) : references.length === 0 ? (
                <EmptyState
                  compact
                  icon={<ClipboardCheck />}
                  title="No approved reference yet"
                  description="Ask a supervisor to approve one."
                />
              ) : (
                <ReferenceOptions
                  references={references}
                  selectedId={referenceId}
                  onSelect={setReferenceId}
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
              <CameraStage idleTitle="Camera is off" idleDescription="Turn it on to check your position." />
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
                  <RecordControl ready={canRecord} missing={missing as string[]} />
                  <CompletedAnalysisReplayAction />
                  <p className="rv-capture__hint">
                    MotionMirror becomes available after an analysis is saved.
                  </p>
                </>
              )}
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
