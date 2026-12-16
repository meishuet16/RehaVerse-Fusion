import { createContext } from 'react';
import type { AuthUser } from './demoAccount';

export interface AuthContextValue {
  user: AuthUser | null;
  /** Returns true when the credentials are accepted. `remember` keeps the session across browser restarts. */
  signIn: (email: string, password: string, remember?: boolean) => boolean;
  signOut: () => void;
}

export const AuthContext = createContext<AuthContextValue | null>(null);
