import { Check, RotateCcw } from 'lucide-react';
import { Component, lazy, Suspense, useRef, useState, type ReactNode } from 'react';
import { Button, ErrorMessage, Skeleton } from '../../../shared/components';
import { ExercisePictogram } from '../../../shared/components/ExercisePictogram';
import { useApiResource } from '../../../shared/hooks/useApiResource';
import { fetchExercises } from '../../../shared/services/exercises';
import type { ExerciseId } from '../../../shared/types/contracts';
import { cx } from '../../../shared/utils/cx';

interface ExerciseOptionsProps {
  selectedId: string | null;
  onSelect: (exerciseId: string | null) => void;
}

const ModelViewer = lazy(() => import('./ModelViewer'));

/** 3D models live in `public/exercises/`. Fallback order: GLB, then photo, then line pictogram. */
const modelFor: Record<ExerciseId, string> = {
  FORWARD_ARM_RAISE: '/exercises/forward-arm-raise.glb',
  SHOULDER_ABDUCTION: '/exercises/shoulder-abduction.glb',
};
/** Starting angle that shows the movement best: side on for a forward raise, front on for abduction. */
const yawFor: Record<ExerciseId, number> = {
  FORWARD_ARM_RAISE: -Math.PI / 2,
  SHOULDER_ABDUCTION: 0,
};
const photoFor: Record<ExerciseId, string> = {
  FORWARD_ARM_RAISE: '/exercises/forward-arm-raise.jpg',
  SHOULDER_ABDUCTION: '/exercises/shoulder-abduction.jpg',
};

/** Catches a viewer chunk that fails to download or a viewer that throws. */
class ViewerBoundary extends Component<{ fallback: ReactNode; children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed ? this.props.fallback : this.props.children;
  }
}

function ExercisePhoto({ exerciseId }: { exerciseId: ExerciseId }) {
  const [failed, setFailed] = useState(false);
  return failed ? (
    <ExercisePictogram exerciseId={exerciseId} size={96} />
  ) : (
    <img src={photoFor[exerciseId]} alt="" loading="lazy" onError={() => setFailed(true)} />
  );
}

function ExerciseMedia({ exerciseId, onClick }: { exerciseId: ExerciseId; onClick: () => void }) {
  const [failed, setFailed] = useState(false);
  const pressed = useRef<{ x: number; y: number } | null>(null);
  const photo = <ExercisePhoto exerciseId={exerciseId} />;
  if (failed) return <span className="rv-xcard__media">{photo}</span>;
  return (
    // Pointer-only shortcut: keyboard and screen reader users select with the card's button.
    <span
      className="rv-xcard__media rv-xcard__media--3d"
      onPointerDown={(event) => {
        pressed.current = { x: event.clientX, y: event.clientY };
      }}
      onClick={(event) => {
        const start = pressed.current;
        // A drag orbits the model; only a still click selects the exercise.
        if (!start || Math.hypot(event.clientX - start.x, event.clientY - start.y) < 5) onClick();
      }}
    >
      <ViewerBoundary fallback={photo}>
        <Suspense fallback={null}>
          <ModelViewer src={modelFor[exerciseId]} yaw={yawFor[exerciseId]} onError={() => setFailed(true)} />
        </Suspense>
      </ViewerBoundary>
    </span>
  );
}

/** The two supported exercises as photo cards. */
export function ExerciseOptions({ selectedId, onSelect }: ExerciseOptionsProps) {
  const { state, reload } = useApiResource(fetchExercises);

  if (state.status === 'loading') {
    return (
      <div className="rv-xcards" aria-busy="true" aria-label="Loading exercises">
        {[0, 1].map((key) => (
          <div key={key} className="rv-xcard">
            <Skeleton width="100%" height={150} />
            <Skeleton width="60%" height={16} />
          </div>
        ))}
      </div>
    );
  }

  if (state.status === 'error') {
    return (
      <ErrorMessage
        title="We couldn't load the exercise list"
        action={
          <Button size="sm" leadingIcon={<RotateCcw />} onClick={reload}>
            Try again
          </Button>
        }
      >
        {state.error.isNetworkError
          ? 'RehaVerse Fusion is not reachable right now. Check that the application is running, then try again.'
          : state.error.message}
      </ErrorMessage>
    );
  }

  return (
    <ul className="rv-xcards" aria-label="Supported exercises">
      {state.data.map((exercise) => {
        const selected = exercise.exercise_id === selectedId;
        return (
          <li key={exercise.exercise_id}>
            <div className={cx('rv-xcard', selected && 'rv-xcard--selected')}>
              <ExerciseMedia
                exerciseId={exercise.exercise_id}
                onClick={() => onSelect(selected ? null : exercise.exercise_id)}
              />
              <button
                type="button"
                className="rv-xcard__select"
                aria-pressed={selected}
                aria-label={`${exercise.label}. ${exercise.summary}`}
                onClick={() => onSelect(selected ? null : exercise.exercise_id)}
              >
                <span className="rv-xcard__title">{exercise.label}</span>
                <span className="rv-xcard__check" aria-hidden="true">
                  {selected && <Check />}
                </span>
              </button>
            </div>
          </li>
        );
      })}
    </ul>
  );
}
