import { MessageSquareText } from 'lucide-react';
import { EmptyState } from '../../shared/components';

/**
 * Human review of saved sessions (owner: P4): inspect feedback sources, add
 * notes, correct or dismiss statements. Phase 0: empty state only.
 */
export function ReviewQueuePanel() {
  return (
    <EmptyState
      icon={<MessageSquareText />}
      title="No sessions awaiting review"
      description="Saved sessions assigned to you will appear here, with the source of each feedback statement."
    />
  );
}
