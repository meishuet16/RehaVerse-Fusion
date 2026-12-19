import { createContext } from 'react';
import type { ApiError } from '../../shared/services/apiClient';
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
  /**
   * Signs out on screen at once, then tells the server. If the server call fails,
   * the HttpOnly cookie may still be valid, so `logoutError` is set (never ignored).
   */
  signOut: () => Promise<void>;
  /** Set when the server could not end the session; cleared by a successful retry. */
  logoutError: ApiError | null;
  /** Asks the server to end the session again after a failed sign-out. */
  retryLogout: () => Promise<void>;
}

export const AuthContext = createContext<AuthContextValue | null>(null);
