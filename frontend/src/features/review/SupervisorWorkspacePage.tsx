import { ClipboardCheck, MessageSquareText } from 'lucide-react';
import { useSearchParams } from 'react-router-dom';
import { WorkspaceGate } from '../../app/routes/WorkspaceGate';
import { Card, PageHeader, StatusLabel, Tabs } from '../../shared/components';
import { ReferenceApprovalPanel } from '../capture';
import { ReviewQueuePanel } from './ReviewQueuePanel';
import type { ReviewQueuePanelProps } from './ReviewQueuePanel';
import { ConnectedReviewWorkspace } from './ConnectedReviewWorkspace';
import type { DisplayProjection } from '../replay';

export function SupervisorWorkspace({
  review,
  projection,
}: {
  review?: ReviewQueuePanelProps;
  projection?: DisplayProjection;
}) {
  // The sidebar links to ?tab=reviews and ?tab=references, so the tab lives in the URL.
  const [params, setParams] = useSearchParams();
  const tab = params.get('tab') === 'reviews' ? 'reviews' : 'references';
  const setTab = (id: string) => setParams({ tab: id }, { replace: true });
  return (
    <Card>
      <Tabs
        label="Supervisor tasks"
        value={tab}
        onChange={setTab}
        items={[
          {
            id: 'references',
            label: 'Reference approval',
            icon: <ClipboardCheck aria-hidden="true" />,
            content: <ReferenceApprovalPanel />,
          },
          {
            id: 'reviews',
            label: 'Session review',
            icon: <MessageSquareText aria-hidden="true" />,
            content: review ? (
              <ReviewQueuePanel {...review} />
            ) : (
              <ConnectedReviewWorkspace projection={projection} />
            ),
          },
        ]}
      />
    </Card>
  );
}

export default function SupervisorWorkspacePage() {
  return (
    <>
      <PageHeader
        eyebrow={<StatusLabel tone="brand">Authorised supervisors</StatusLabel>}
        title="Supervisor Workspace"
        description="Approve reference movements and review trainees' sessions. You decide what each result means — automated feedback can be annotated, corrected or dismissed."
      />
      <WorkspaceGate role="supervisor">
        <SupervisorWorkspace />
      </WorkspaceGate>
    </>
  );
}
