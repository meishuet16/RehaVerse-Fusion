/**
 * DEMO ONLY. Until the backend authentication API exists (P1 auth work, see
 * docs/architecture/AUTH_DESIGN.md) sign-in is checked against these
 * hardcoded accounts in the browser, one per role. It is not a security
 * boundary: the backend must still authorise every request. Remove this file
 * when real sign-in is wired in. Documented in docs/ui/README.md.
 */
export type Role = 'Trainee' | 'Supervisor' | 'Evaluator';

/** A supervisor-approved reference movement (demo data until the reference API exists). */
export interface ApprovedReference {
  id: string;
  exerciseId: 'FORWARD_ARM_RAISE' | 'SHOULDER_ABDUCTION';
  name: string;
  version: string;
  source: string;
}

export interface AuthUser {
  email: string;
  displayName: string;
  role: Role;
  /** Demo only: references already approved for this trainee. */
  approvedReferences?: readonly ApprovedReference[];
}

export const DEMO_PASSWORD = 'demo1234';

export const demoUser: AuthUser = {
  email: 'demo@rehaverse.local',
  displayName: 'Demo User',
  role: 'Trainee',
  approvedReferences: [
    {
      id: 'ref-far-v3',
      exerciseId: 'FORWARD_ARM_RAISE',
      name: 'Forward raise, slow',
      version: 'v3',
      source: 'Recorded by supervisor',
    },
    {
      id: 'ref-far-v1',
      exerciseId: 'FORWARD_ARM_RAISE',
      name: 'Forward raise, standard',
      version: 'v1',
      source: 'Synthetic sample',
    },
    {
      id: 'ref-sab-v2',
      exerciseId: 'SHOULDER_ABDUCTION',
      name: 'Side raise, standard',
      version: 'v2',
      source: 'Recorded by supervisor',
    },
  ],
};
export const supervisorUser: AuthUser = {
  email: 'supervisor@rehaverse.local',
  displayName: 'Demo Supervisor',
  role: 'Supervisor',
};
export const evaluatorUser: AuthUser = {
  email: 'evaluator@rehaverse.local',
  displayName: 'Demo Evaluator',
  role: 'Evaluator',
};

export const DEMO_ACCOUNTS: readonly AuthUser[] = [demoUser, supervisorUser, evaluatorUser];

export function findDemoAccount(email: string): AuthUser | null {
  const wanted = email.trim().toLowerCase();
  return DEMO_ACCOUNTS.find((account) => account.email === wanted) ?? null;
}
