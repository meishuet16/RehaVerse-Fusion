import { useCallback, useMemo, useState, type ReactNode } from 'react';
import { AuthContext, type AuthContextValue } from './AuthContext';
import { DEMO_PASSWORD, findDemoAccount, type AuthUser } from './demoAccount';

const SESSION_KEY = 'rv-demo-session';

/** Only a marker is stored, never the password. */
function loadSession(): AuthUser | null {
  try {
    const raw = window.localStorage.getItem(SESSION_KEY) ?? window.sessionStorage.getItem(SESSION_KEY);
    return raw ? findDemoAccount(raw) : null;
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
    const account = findDemoAccount(email);
    if (!account || password !== DEMO_PASSWORD) return null;
    try {
      (remember ? window.localStorage : window.sessionStorage).setItem(SESSION_KEY, account.email);
    } catch {
      /* storage unavailable: the session lasts until the page is closed */
    }
    setUser(account);
    return account;
  }, []);

  const signOut = useCallback(() => {
    clearSession();
    setUser(null);
  }, []);

  const value = useMemo(() => ({ user, signIn, signOut }), [user, signIn, signOut]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
