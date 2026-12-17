import { render } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';
import { AppRoutes } from '../src/app/routes/AppRoutes';
import { AuthProvider, type AuthUser } from '../src/features/auth';

export const demoUser: AuthUser = {
  displayName: 'Demo User',
  role: 'Trainee',
  email: 'demo@rehaverse.local',
  approvedReferences: [
    {
      id: 'ref-far-v3',
      exerciseId: 'FORWARD_ARM_RAISE',
      name: 'Forward raise, slow',
      version: 'v3',
      source: 'Recorded by supervisor',
    },
    {
      id: 'ref-far-v1',
      exerciseId: 'FORWARD_ARM_RAISE',
      name: 'Forward raise, standard',
      version: 'v1',
      source: 'Synthetic sample',
    },
    {
      id: 'ref-sab-v2',
      exerciseId: 'SHOULDER_ABDUCTION',
      name: 'Side raise, standard',
      version: 'v2',
      source: 'Recorded by supervisor',
    },
  ],
};
export const supervisorUser: AuthUser = { displayName: 'Demo Supervisor', role: 'Supervisor' };
export const evaluatorUser: AuthUser = { displayName: 'Demo Evaluator', role: 'Evaluator' };

/** Renders the app at `path`. Signed in as the demo trainee unless `user` is given (`null` = signed out). `restore` makes the provider ask the server who is signed in, as a fresh page load does. */
export function renderAt(
  path: string,
  { user = demoUser, restore = false }: { user?: AuthUser | null; restore?: boolean } = {},
) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider initialUser={restore ? undefined : user}>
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

/** Answers each fetch by URL suffix. Unlisted paths fail loudly so a test cannot pass on a silent call. */
export function mockFetchRoutes(routes: Record<string, { status?: number; body: unknown }>) {
  const fetchMock = vi.fn(async (input: RequestInfo | URL, _init?: RequestInit) => {
    const url = String(input);
    const key = Object.keys(routes).find((suffix) => url.endsWith(suffix));
    if (!key) throw new Error(`Unexpected fetch ${url}`);
    const { status = 200, body } = routes[key];
    return new Response(JSON.stringify(body), {
      status,
      headers: { 'Content-Type': 'application/json', 'X-Request-ID': 'test-request' },
    });
  });
  vi.stubGlobal('fetch', fetchMock);
  return fetchMock;
}
