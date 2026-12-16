import { Check, RotateCcw } from 'lucide-react';
import { Button, ErrorMessage, Skeleton } from '../../../shared/components';
import { ExercisePictogram } from '../../../shared/components/ExercisePictogram';
import { useApiResource } from '../../../shared/hooks/useApiResource';
import { fetchExercises } from '../../../shared/services/exercises';
import { cx } from '../../../shared/utils/cx';

interface ExerciseOptionsProps {
  selectedId: string | null;
  onSelect: (exerciseId: string | null) => void;
}

/** The two supported exercises as a compact radio-style list. */
export function ExerciseOptions({ selectedId, onSelect }: ExerciseOptionsProps) {
  const { state, reload } = useApiResource(fetchExercises);

  if (state.status === 'loading') {
    return (
      <div className="rv-options" aria-busy="true" aria-label="Loading exercises">
        {[0, 1].map((key) => (
          <div key={key} className="rv-option">
            <Skeleton width={56} height={56} />
            <div className="rv-option__body">
              <Skeleton width="45%" height={16} />
              <Skeleton width="80%" />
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
    <ul className="rv-options" aria-label="Supported exercises">
      {state.data.map((exercise) => {
        const selected = exercise.exercise_id === selectedId;
        return (
          <li key={exercise.exercise_id}>
            <button
              type="button"
              className={cx('rv-option', selected && 'rv-option--selected')}
              aria-pressed={selected}
              onClick={() => onSelect(selected ? null : exercise.exercise_id)}
            >
              <ExercisePictogram exerciseId={exercise.exercise_id} size={56} />
              <span className="rv-option__body">
                <span className="rv-option__title">{exercise.label}</span>
                <span className="rv-option__summary">{exercise.summary}</span>
              </span>
              <span className="rv-option__check" aria-hidden="true">
                {selected && <Check />}
              </span>
            </button>
          </li>
        );
      })}
    </ul>
  );
}
