import { ClipboardCheck, RotateCcw } from 'lucide-react';
import { useCallback, useEffect } from 'react';
import { Button, EmptyState, ErrorMessage, Skeleton } from '../../../shared/components';
import { useApiResource } from '../../../shared/hooks/useApiResource';
import { fetchReferences, type ReferenceSummary } from '../../../shared/services/references';
import type { ExerciseId } from '../../../shared/types/contracts';
import type { ApprovedReference } from '../../auth';
import { ReferenceOptions } from './ReferenceOptions';

interface ReferenceStepProps {
  exerciseId: ExerciseId;
  selected: ApprovedReference | null;
  onSelect: (reference: ApprovedReference | null) => void;
  /** True only while the selected id + revision is confirmed by a successful fresh load. */
  onValidated: (valid: boolean) => void;
}

function toApproved(summary: ReferenceSummary): ApprovedReference {
  return {
    id: summary.reference_id,
    revision: summary.revision,
    exerciseId: summary.exercise_id,
    name: summary.name,
    version: `v${summary.revision}`,
    source: summary.source,
  };
}

/**
 * Loads the references the server lets this trainee use for the exercise (approved revisions
 * only). Mount it with `key={exerciseId}`: it then reloads on each visit and exercise change, so a
 * list is never older than the visit.
 * A selection that is missing from the fresh list (withdrawn or superseded) is cleared.
 */
export function ReferenceStep({ exerciseId, selected, onSelect, onValidated }: ReferenceStepProps) {
  const loader = useCallback((signal: AbortSignal) => fetchReferences(exerciseId, signal), [exerciseId]);
  const { state, reload } = useApiResource(loader);

  const available =
    state.status === 'success'
      ? state.data.filter((item) => item.approval_status === 'APPROVED').map(toApproved)
      : null;
  const stillAvailable =
    available !== null &&
    selected !== null &&
    available.some((item) => item.id === selected.id && item.revision === selected.revision);

  useEffect(() => {
    if (available !== null && selected !== null && !stillAvailable) onSelect(null);
  }, [available, selected, stillAvailable, onSelect]);

  // Fail closed: not valid while loading or after an error, and reset on every visit (mount).
  useEffect(() => {
    onValidated(stillAvailable);
  }, [stillAvailable, onValidated]);

  if (state.status === 'loading') {
    return (
      <div className="rv-rcards" aria-busy="true" aria-label="Loading references">
        {[0, 1].map((key) => (
          <Skeleton key={key} width="100%" height={96} />
        ))}
      </div>
    );
  }

  if (state.status === 'error') {
    return (
      <ErrorMessage
        title="We couldn't load the approved references"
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

  if (available === null || available.length === 0) {
    return (
      <EmptyState
        compact
        icon={<ClipboardCheck />}
        title="No approved reference yet"
        description="Ask a supervisor to approve one."
      />
    );
  }

  return <ReferenceOptions references={available} selected={selected} onSelect={onSelect} />;
}
