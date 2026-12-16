import { useCallback, useMemo, useState, type ReactNode } from 'react';
import { AuthContext, type AuthContextValue } from './AuthContext';
import { DEMO_ACCOUNT, demoUser, type AuthUser } from './demoAccount';

const SESSION_KEY = 'rv-demo-session';

/** Only a marker is stored, never the password. */
function loadSession(): AuthUser | null {
  try {
    const raw = window.localStorage.getItem(SESSION_KEY) ?? window.sessionStorage.getItem(SESSION_KEY);
    return raw === DEMO_ACCOUNT.email ? demoUser : null;
  } catch {
    return null;
  }
}

function clearSession() {
  try {
    window.localStorage.removeItem(SESSION_KEY);
    window.sessionStorage.removeItem(SESSION_KEY);
  } catch {
    /* storage unavailable: nothing to clear */
  }
}

interface AuthProviderProps {
  children: ReactNode;
  /** Tests and stories can start signed in (or out) without touching storage. */
  initialUser?: AuthUser | null;
}

export function AuthProvider({ children, initialUser }: AuthProviderProps) {
  const [user, setUser] = useState<AuthUser | null>(() =>
    initialUser !== undefined ? initialUser : loadSession(),
  );

  const signIn = useCallback<AuthContextValue['signIn']>((email, password, remember = false) => {
    if (email.trim().toLowerCase() !== DEMO_ACCOUNT.email || password !== DEMO_ACCOUNT.password) {
      return false;
    }
    try {
      (remember ? window.localStorage : window.sessionStorage).setItem(SESSION_KEY, DEMO_ACCOUNT.email);
    } catch {
      /* storage unavailable: the session lasts until the page is closed */
    }
    setUser(demoUser);
    return true;
  }, []);

  const signOut = useCallback(() => {
    clearSession();
    setUser(null);
  }, []);

  const value = useMemo(() => ({ user, signIn, signOut }), [user, signIn, signOut]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
