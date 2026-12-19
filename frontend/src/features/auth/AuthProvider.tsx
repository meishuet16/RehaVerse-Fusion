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
  // False once a sign-in/sign-out starts: the initial /auth/me answer must not overwrite it.
  const restoreCurrent = useRef(true);
  // Counts successful sign-ins. A logout retry bound to an older count must not end a newer session.
  const sessionEpoch = useRef(0);
  const failedLogoutEpoch = useRef(0);

  useEffect(() => {
    if (known) return;
    let cancelled = false;
    fetchCurrentUser()
      .then((current) => {
        // A sign-in or sign-out that began meanwhile is newer than this restore result.
        if (!cancelled && restoreCurrent.current) setUser(current);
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
    (email, password) => {
      restoreCurrent.current = false;
      setLoading(false); // the pending restore is superseded; do not keep the app on "Checking…"
      return serialize(async () => {
        const account = await login(email, password);
        if (account) {
          sessionEpoch.current += 1;
          setUser(account);
          // A new session replaces the cookie, so an old failed sign-out no longer matters.
          setLogoutError(null);
        }
        return account;
      });
    },
    [serialize],
  );

  const endServerSession = useCallback(async (epoch: number) => {
    try {
      await logout();
      setLogoutError(null);
    } catch (error) {
      failedLogoutEpoch.current = epoch;
      setLogoutError(
        error instanceof ApiError
          ? error
          : new ApiError(0, 'UNKNOWN', 'The server could not end your session.', null),
      );
    }
  }, []);

  const signOut = useCallback<AuthContextValue['signOut']>(async () => {
    restoreCurrent.current = false;
    setLoading(false);
    setUser(null);
    const epoch = sessionEpoch.current;
    await serialize(() => endServerSession(epoch));
  }, [endServerSession, serialize]);

  const retryLogout = useCallback(
    () =>
      serialize(async () => {
        // Checked when it runs, after any queued sign-in has finished: a retry for the old
        // session must not revoke the session that sign-in just created.
        if (sessionEpoch.current !== failedLogoutEpoch.current) {
          setLogoutError(null);
          return;
        }
        await endServerSession(sessionEpoch.current);
      }),
    [endServerSession, serialize],
  );

  const value = useMemo(
    () => ({ user, loading, signIn, signOut, logoutError, retryLogout }),
    [user, loading, signIn, signOut, logoutError, retryLogout],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
