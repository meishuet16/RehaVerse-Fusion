/**
 * DEMO ONLY. Until the backend authentication API exists (P1 auth work, see
 * docs/architecture/AUTH_DESIGN.md) sign-in is checked against this single
 * hardcoded account in the browser. It is not a security boundary: the
 * backend must still authorise every request. Remove this file when real
 * sign-in is wired in. Documented in docs/ui/README.md.
 */
export const DEMO_ACCOUNT = {
  email: 'demo@rehaverse.local',
  password: 'demo1234',
  displayName: 'Demo User',
  role: 'Trainee',
} as const;

export interface AuthUser {
  email: string;
  displayName: string;
  role: string;
}

export const demoUser: AuthUser = {
  email: DEMO_ACCOUNT.email,
  displayName: DEMO_ACCOUNT.displayName,
  role: DEMO_ACCOUNT.role,
};
