import { Lock } from 'lucide-react';
import type { ReactNode } from 'react';
import { useAuth } from '../../features/auth';
import { ButtonLink, Card, EmptyState } from '../../shared/components';
import { paths } from './navigation';

interface WorkspaceGateProps {
  /** Role required to see the protected content. */
  role: 'supervisor';
  children: ReactNode;
}

/**
 * Route boundary for protected workspaces.
 *
 * This is a presentation boundary only. Real protection is enforced by the
 * backend on every request (see docs/architecture/AUTH_DESIGN.md). With the
 * demo sign-in only the demo supervisor account satisfies this gate; any other
 * identity never causes protected records to be requested or rendered.
 */
export function WorkspaceGate({ role, children }: WorkspaceGateProps) {
  const { user } = useAuth();
  const currentRoles: string[] = user ? [user.role.toLowerCase()] : [];
  if (currentRoles.includes(role)) return <>{children}</>;

  return (
    <Card>
      <EmptyState
        icon={<Lock />}
        title="Supervisor sign-in required"
        description="This workspace is for authorised supervisors who approve reference movements and review sessions. Sign in with a supervisor account to open it."
        action={
          <ButtonLink to={paths.overview} variant="secondary">
            Back to Overview
          </ButtonLink>
        }
      />
    </Card>
  );
}
