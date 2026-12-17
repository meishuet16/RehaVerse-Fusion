/**
 * DEMO ONLY. Until the backend authentication API exists (P1 auth work, see
 * docs/architecture/AUTH_DESIGN.md) sign-in is checked against these
 * hardcoded accounts in the browser, one per role. It is not a security
 * boundary: the backend must still authorise every request. Remove this file
 * when real sign-in is wired in. Documented in docs/ui/README.md.
 */
export type Role = 'Trainee' | 'Supervisor' | 'Evaluator';

export interface AuthUser {
  email: string;
  displayName: string;
  role: Role;
}

export const DEMO_PASSWORD = 'demo1234';

export const demoUser: AuthUser = {
  email: 'demo@rehaverse.local',
  displayName: 'Demo User',
  role: 'Trainee',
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
