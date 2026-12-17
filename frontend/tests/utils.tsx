import { render } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import { AppRoutes } from '../src/app/routes/AppRoutes';
import { AuthProvider, demoUser, type AuthUser } from '../src/features/auth';

/** Renders the app at `path`. Signed in as the demo trainee unless `user` is given (`null` = signed out). */
export function renderAt(path: string, { user = demoUser }: { user?: AuthUser | null } = {}) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider initialUser={user}>
        <AppRoutes />
      </AuthProvider>
    </MemoryRouter>,
  );
}

export const exercisesPayload = {
  data: [
    {
      exercise_id: 'FORWARD_ARM_RAISE',
      label: 'Forward Arm Raise',
      summary: 'Raise one arm forward and upward in front of the body.',
    },
    {
      exercise_id: 'SHOULDER_ABDUCTION',
      label: 'Shoulder Abduction',
      summary: 'Raise one arm out to the side and upward.',
    },
  ],
  request_id: 'test-request',
};

export function mockFetchJson(body: unknown, status = 200) {
  const fetchMock = vi.fn().mockImplementation(() =>
    Promise.resolve(
      new Response(JSON.stringify(body), {
        status,
        headers: { 'Content-Type': 'application/json', 'X-Request-ID': 'test-request' },
      }),
    ),
  );
  vi.stubGlobal('fetch', fetchMock);
  return fetchMock;
}
