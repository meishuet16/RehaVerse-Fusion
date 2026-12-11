import { ClipboardCheck } from 'lucide-react';
import { EmptyState } from '../../shared/components';

/**
 * Supervisor reference approval (owner: P1).
 * Rendered only inside the supervisor workspace gate. Phase 0: empty state only.
 */
export function ReferenceApprovalPanel() {
  return (
    <EmptyState
      icon={<ClipboardCheck />}
      title="No reference drafts to review"
      description="Reference movements recorded for approval will be listed here. Approved revisions cannot be changed afterwards."
    />
  );
}
