import { StrictMode, type ReactNode } from 'react';
import { BrowserRouter } from 'react-router-dom';
import { AuthProvider } from '../../features/auth';

/**
 * Application-wide providers. Authentication (demo sign-in for now) lives in
 * features/auth. Future additions (owned by P1): user preferences. Keep feature-specific state inside features.
 */
export function AppProviders({ children }: { children: ReactNode }) {
  return (
    <StrictMode>
      <BrowserRouter>
        <AuthProvider>{children}</AuthProvider>
      </BrowserRouter>
    </StrictMode>
  );
}
