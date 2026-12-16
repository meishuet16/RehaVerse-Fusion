import { lazy, Suspense } from 'react';
import { Navigate, Outlet, Route, Routes } from 'react-router-dom';
import { LoginPage, RequireAuth, useAuth } from '../../features/auth';
import { LoadingState } from '../../shared/components';
import { AppShell } from '../layouts/AppShell';
import { homePathFor, paths } from './navigation';
import { NotFoundPage } from './NotFoundPage';

/*
 * Feature pages are lazy-loaded so each module stays independent and ships
 * in its own chunk. Each page is owned by the module listed in
 * docs/architecture/MODULE_OWNERSHIP.md.
 */
const OverviewPage = lazy(() => import('../../features/overview'));
const ExercisesPage = lazy(() => import('../../features/capture'));
const MotionMirrorPage = lazy(() => import('../../features/replay'));
const SessionsPage = lazy(() => import('../../features/sessions'));
const SupervisorWorkspacePage = lazy(() => import('../../features/review'));
const ResearchLabPage = lazy(() => import('../../features/benchmark'));
const SettingsPage = lazy(() => import('../../features/settings'));

const pageFallback = <LoadingState label="Loading page…" />;

/** Trainees land on the welcome page; reviewers and evaluators go straight to their own workspace. */
function HomeRoute() {
  const { user } = useAuth();
  if (user && user.role !== 'Trainee') return <Navigate to={homePathFor(user.role)} replace />;
  return <OverviewPage />;
}

export function AppRoutes() {
  return (
    <Routes>
      <Route path={paths.login} element={<LoginPage />} />
      <Route element={<RequireAuth loginPath={paths.login} />}>
        <Route element={<AppShell />}>
          <Route
            element={
              <Suspense fallback={pageFallback}>
                <Outlet />
              </Suspense>
            }
          >
            <Route index element={<HomeRoute />} />
            <Route path={paths.exercises} element={<ExercisesPage />} />
            <Route path={paths.motionMirror} element={<MotionMirrorPage />} />
            <Route path={paths.sessions} element={<SessionsPage />} />
            <Route path={paths.supervisor} element={<SupervisorWorkspacePage />} />
            <Route path={paths.research} element={<ResearchLabPage />} />
            <Route path={paths.settings} element={<SettingsPage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Route>
        </Route>
      </Route>
    </Routes>
  );
}
