import { RotateCcw, ShieldCheck } from 'lucide-react';
import type { ReactNode } from 'react';
import { useApiResource } from '../hooks/useApiResource';
import { fetchExercises } from '../services/exercises';
import type { ExerciseSummary } from '../types/contracts';
import { cx } from '../utils/cx';
import { Button } from './Button';
import { ExercisePictogram } from './ExercisePictogram';
import { ErrorMessage, Skeleton, StatusLabel } from './Feedback';
import './ExerciseCatalog.css';

interface ExerciseCatalogProps {
  /** Optional per-exercise footer, e.g. a selection control. */
  renderAction?: (exercise: ExerciseSummary) => ReactNode;
  selectedId?: string | null;
}

/**
 * The two supported exercise categories, loaded from the API.
 * Identifies categories only — it never prescribes range, repetitions or intensity.
 */
export function ExerciseCatalog({ renderAction, selectedId }: ExerciseCatalogProps) {
  const { state, reload } = useApiResource(fetchExercises);

  if (state.status === 'loading') {
    return (
      <div className="rv-exercise-grid" aria-busy="true" aria-label="Loading exercises">
        {[0, 1].map((key) => (
          <div key={key} className="rv-exercise-card">
            <Skeleton width={72} height={72} />
            <div className="rv-exercise-card__body">
              <Skeleton width="55%" height={16} />
              <Skeleton width="90%" />
              <Skeleton width="70%" />
            </div>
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
    <ul className="rv-exercise-grid" aria-label="Supported exercises">
      {state.data.map((exercise) => (
        <li
          key={exercise.exercise_id}
          className={cx(
            'rv-exercise-card',
            selectedId === exercise.exercise_id && 'rv-exercise-card--selected',
          )}
        >
          <ExercisePictogram exerciseId={exercise.exercise_id} size={72} />
          <div className="rv-exercise-card__body">
            <h3 className="rv-exercise-card__title">{exercise.label}</h3>
            <p className="rv-exercise-card__summary">{exercise.summary}</p>
            <div className="rv-exercise-card__meta">
              <StatusLabel tone="neutral" icon={<ShieldCheck aria-hidden="true" />}>
                Approved reference required
              </StatusLabel>
            </div>
            {renderAction && <div className="rv-exercise-card__action">{renderAction(exercise)}</div>}
          </div>
        </li>
      ))}
    </ul>
  );
}
