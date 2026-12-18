/** Isolated visual harness for the connected review UI. All responses are synthetic. */
import { MemoryRouter } from 'react-router-dom';
import { AuthProvider } from '../../src/features/auth';
import { supervisorUser } from '../utils';
import { SupervisorWorkspace } from '../../src/features/review/SupervisorWorkspacePage';
import { Notice, PageHeader } from '../../src/shared/components';
import { projection } from './sharedAnalysisFixture';

export function ReviewIntegrationPoc() {
  return (
    <main style={{ maxWidth: 1100, margin: '0 auto', padding: 20, display: 'grid', gap: 16 }}>
      <PageHeader title="Supervisor Workspace" description="Session review integration preview" />
      <Notice title="Synthetic UI preview" tone="neutral">
        Test-only responses and display projection. No real session or review is stored.
      </Notice>
      <AuthProvider initialUser={supervisorUser}>
        <MemoryRouter initialEntries={['/supervisor?tab=reviews&sessionId=synthetic-session-01']}>
          <SupervisorWorkspace projection={projection} />
        </MemoryRouter>
      </AuthProvider>
    </main>
  );
}
