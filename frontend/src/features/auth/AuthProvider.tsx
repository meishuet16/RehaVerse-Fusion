import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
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

  // Login, logout and retry run one at a time, in the order requested. Otherwise a slow logout
  // could reach the server after a new login and end the session that login just created.
  const queue = useRef<Promise<unknown>>(Promise.resolve());
  const serialize = useCallback(<T,>(task: () => Promise<T>): Promise<T> => {
    const run = queue.current.then(task, task);
    queue.current = run.catch(() => undefined);
    return run;
  }, []);

  const signIn = useCallback<AuthContextValue['signIn']>(
    (email, password) =>
      serialize(async () => {
        const account = await login(email, password);
        if (account) {
          setUser(account);
          // A new session replaces the cookie, so an old failed sign-out no longer matters.
          setLogoutError(null);
        }
        return account;
      }),
    [serialize],
  );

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
    await serialize(endServerSession);
  }, [endServerSession, serialize]);

  const retryLogout = useCallback(() => serialize(endServerSession), [endServerSession, serialize]);

  const value = useMemo(
    () => ({ user, loading, signIn, signOut, logoutError, retryLogout }),
    [user, loading, signIn, signOut, logoutError, retryLogout],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
