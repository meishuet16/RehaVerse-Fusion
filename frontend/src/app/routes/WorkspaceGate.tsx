import { Lock } from 'lucide-react';
import type { ReactNode } from 'react';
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
 * backend on every request (see docs/architecture/AUTH_DESIGN.md). Until
 * authentication exists, no identity can satisfy this gate, so protected
 * records are never requested or rendered.
 */
export function WorkspaceGate({ role, children }: WorkspaceGateProps) {
  const currentRoles: string[] = []; // populated by the future auth provider (P1)
  if (currentRoles.includes(role)) return <>{children}</>;

  return (
    <Card>
      <EmptyState
        icon={<Lock />}
        title="Supervisor sign-in required"
        description="This workspace is for authorised supervisors who approve reference movements and review sessions. Supervisor sign-in is not available in this version of RehaVerse Fusion."
        action={
          <ButtonLink to={paths.overview} variant="secondary">
            Back to Overview
          </ButtonLink>
        }
      />
    </Card>
  );
}
