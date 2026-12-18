import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuth } from './useAuth';

/**
 * Presentation guard: sends signed-out visitors to the login page. Real
 * protection is enforced by the backend on every request.
 */
export function RequireAuth({ loginPath }: { loginPath: string }) {
  const { user, loading } = useAuth();
  const location = useLocation();
  if (loading)
    return (
      <p role="status" className="rv-auth-checking">
        Checking your session…
      </p>
    );
  if (!user) return <Navigate to={loginPath} replace state={{ from: location.pathname }} />;
  return <Outlet />;
}
