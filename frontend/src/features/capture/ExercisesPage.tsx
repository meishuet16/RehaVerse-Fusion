import { Check, ClipboardCheck, Video } from 'lucide-react';
import { useState } from 'react';
import {
  Button,
  Card,
  CardHeader,
  EmptyState,
  ExerciseCatalog,
  Field,
  PageHeader,
  Select,
} from '../../shared/components';
import { CameraStage } from '../perception';
import { SessionStepper, type StepState } from './components/SessionStepper';
import { CompletedAnalysisReplayAction } from './components/CompletedAnalysisReplayAction';
import './ExercisesPage.css';

export default function ExercisesPage() {
  const [exerciseId, setExerciseId] = useState<string | null>(null);

  const steps: { label: string; state: StepState }[] = [
    { label: 'Exercise', state: exerciseId ? 'complete' : 'current' },
    { label: 'Approved reference', state: exerciseId ? 'current' : 'upcoming' },
    { label: 'Camera setup', state: 'upcoming' },
    { label: 'Record', state: 'upcoming' },
  ];

  return (
    <>
      <PageHeader
        eyebrow="New session"
        title="Exercises"
        description="Choose an exercise and an approved reference movement, then set up your camera to record."
      />

      <SessionStepper steps={steps} />

      <div className="rv-capture">
        <div className="rv-capture__column">
          <Card aria-labelledby="capture-exercise">
            <CardHeader
              titleId="capture-exercise"
              title="1. Choose an exercise"
              description="Only these two exercises are supported."
            />
            <ExerciseCatalog
              selectedId={exerciseId}
              renderAction={(exercise) => {
                const selected = exercise.exercise_id === exerciseId;
                return (
                  <Button
                    size="sm"
                    variant={selected ? 'subtle' : 'secondary'}
                    aria-pressed={selected}
                    leadingIcon={selected ? <Check /> : undefined}
                    onClick={() => setExerciseId(selected ? null : exercise.exercise_id)}
                  >
                    {selected ? 'Selected' : 'Select'}
                  </Button>
                );
              }}
            />
          </Card>

          <Card aria-labelledby="capture-reference">
            <CardHeader
              titleId="capture-reference"
              title="2. Choose an approved reference"
              description="Your movement is compared with a reference approved by your supervisor."
            />
            <Field
              label="Reference movement"
              hint={
                exerciseId
                  ? 'No references have been approved for this exercise yet.'
                  : 'Choose an exercise first.'
              }
            >
              <Select options={[]} placeholder="No approved references available" defaultValue="" disabled />
            </Field>
            <div className="rv-capture__reference-empty">
              <EmptyState
                compact
                icon={<ClipboardCheck />}
                title="No approved reference yet"
                description="A supervisor needs to record and approve a reference movement before you can start a session."
              />
            </div>
          </Card>
        </div>

        <Card className="rv-capture__camera" aria-labelledby="capture-camera">
          <CardHeader
            titleId="capture-camera"
            title="3. Camera setup and recording"
            description="Stand so your whole upper body is visible, as shown by the guide."
          />
          <CameraStage />
          <div className="rv-capture__record">
            <Button variant="primary" leadingIcon={<Video />} disabled aria-describedby="record-hint">
              Start recording
            </Button>
            <p id="record-hint" className="rv-capture__hint">
              Recording becomes available after you select an approved reference.
            </p>
            <CompletedAnalysisReplayAction />
            <p className="rv-capture__hint">MotionMirror becomes available after an analysis is saved.</p>
          </div>
        </Card>
      </div>
    </>
  );
}
