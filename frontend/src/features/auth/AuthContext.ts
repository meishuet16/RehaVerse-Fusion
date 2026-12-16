import { createContext } from 'react';
import type { AuthUser } from './demoAccount';

export interface AuthContextValue {
  user: AuthUser | null;
  /** Returns the signed-in user, or null when the credentials are rejected. `remember` keeps the session across browser restarts. */
  signIn: (email: string, password: string, remember?: boolean) => AuthUser | null;
  signOut: () => void;
}

export const AuthContext = createContext<AuthContextValue | null>(null);
