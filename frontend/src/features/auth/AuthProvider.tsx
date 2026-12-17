import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react';
import { AuthContext, type AuthContextValue } from './AuthContext';
import { fetchCurrentUser, login, logout } from './authApi';
import { ApiError } from '../../shared/services/apiClient';
import type { AuthUser } from './types';

interface AuthProviderProps {
  children: ReactNode;
  /** Tests and stories can start signed in (or out) without asking the server. */
  initialUser?: AuthUser | null;
}

/**
 * The session lives in an HttpOnly cookie that the server sets, so nothing
 * about it is stored in the browser. On load we ask the server who we are.
 */
export function AuthProvider({ children, initialUser }: AuthProviderProps) {
  const known = initialUser !== undefined;
  const [user, setUser] = useState<AuthUser | null>(known ? initialUser : null);
  const [loading, setLoading] = useState(!known);
  const [logoutError, setLogoutError] = useState<ApiError | null>(null);

  useEffect(() => {
    if (known) return;
    let cancelled = false;
    fetchCurrentUser()
      .then((current) => {
        if (!cancelled) setUser(current);
      })
      .catch(() => {
        /* service unreachable: stay signed out, the login page reports it on submit */
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [known]);

  const signIn = useCallback<AuthContextValue['signIn']>(async (email, password) => {
    const account = await login(email, password);
    if (account) setUser(account);
    return account;
  }, []);

  const endServerSession = useCallback(async () => {
    try {
      await logout();
      setLogoutError(null);
    } catch (error) {
      setLogoutError(
        error instanceof ApiError
          ? error
          : new ApiError(0, 'UNKNOWN', 'The server could not end your session.', null),
      );
    }
  }, []);

  const signOut = useCallback<AuthContextValue['signOut']>(async () => {
    setUser(null);
    await endServerSession();
  }, [endServerSession]);

  const value = useMemo(
    () => ({ user, loading, signIn, signOut, logoutError, retryLogout: endServerSession }),
    [user, loading, signIn, signOut, logoutError, endServerSession],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
