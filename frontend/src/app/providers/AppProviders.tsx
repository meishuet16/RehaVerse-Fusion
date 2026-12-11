import { StrictMode, type ReactNode } from 'react';
import { BrowserRouter } from 'react-router-dom';

/**
 * Application-wide providers. Future additions (owned by P1): authentication
 * session, user preferences. Keep feature-specific state inside features.
 */
export function AppProviders({ children }: { children: ReactNode }) {
  return (
    <StrictMode>
      <BrowserRouter>{children}</BrowserRouter>
    </StrictMode>
  );
}
