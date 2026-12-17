import { createContext } from 'react';
import type { AuthUser } from './types';

export interface AuthContextValue {
  user: AuthUser | null;
  /** True until the first check for an existing server session has finished. */
  loading: boolean;
  /**
   * Resolves to the signed-in user, or null when the credentials are rejected.
   * Rejects with an ApiError when the service cannot be reached.
   */
  signIn: (email: string, password: string) => Promise<AuthUser | null>;
  /** Signs out on screen at once, then tells the server; a failure to reach it is ignored. */
  signOut: () => Promise<void>;
}

export const AuthContext = createContext<AuthContextValue | null>(null);
