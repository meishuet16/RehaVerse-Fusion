import { ClipboardCheck, MessageSquareText } from 'lucide-react';
import { useState } from 'react';
import { WorkspaceGate } from '../../app/routes/WorkspaceGate';
import { Card, PageHeader, StatusLabel, Tabs } from '../../shared/components';
import { ReferenceApprovalPanel } from '../capture';
import { ReviewQueuePanel } from './ReviewQueuePanel';
import type { ReviewQueuePanelProps } from './ReviewQueuePanel';

export function SupervisorWorkspace({ review }: { review?: ReviewQueuePanelProps }) {
  const [tab, setTab] = useState('references');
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
            content: <ReviewQueuePanel {...review} />,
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
