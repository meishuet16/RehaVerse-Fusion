import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { exercisesPayload, mockFetchRoutes, referenceEnvelope, referenceRow, renderAt } from './utils';

const EMAIL = 'demo@rehaverse.local';
const PASSWORD = 'demo1234';

const ok = (body: unknown) => ({ body: { data: body, request_id: 'test-request' } });
const unauthenticated = {
  status: 401,
  body: {
    error: { code: 'UNAUTHENTICATED', message: 'Incorrect login or password.' },
    request_id: 'test-request',
  },
};

afterEach(() => {
  vi.unstubAllGlobals();
});

describe('login', () => {
  it('sends signed-out visitors to the login page', async () => {
    renderAt('/exercises', { user: null });
    expect(await screen.findByRole('heading', { level: 1, name: 'Sign in' })).toBeInTheDocument();
    expect(screen.queryByRole('navigation', { name: 'Main' })).not.toBeInTheDocument();
  });

  it('rejects empty and wrong credentials without revealing which field was wrong', async () => {
    mockFetchRoutes({ '/auth/login': unauthenticated });
    renderAt('/login', { user: null });
    await userEvent.click(screen.getByRole('button', { name: 'Sign in' }));
    expect(await screen.findByText('Enter your email.')).toBeInTheDocument();
    expect(screen.getByText('Enter your password.')).toBeInTheDocument();

    await userEvent.type(screen.getByLabelText('Email'), EMAIL);
    await userEvent.type(screen.getByLabelText('Password'), 'wrong-password');
    await userEvent.click(screen.getByRole('button', { name: 'Sign in' }));
    expect(await screen.findByText('Email or password is incorrect.')).toBeInTheDocument();
  });

  it('signs in through the API and opens the app', async () => {
    const fetchMock = mockFetchRoutes({
      '/auth/login': ok({ pseudonym: 'trainee-demo', role: 'TRAINEE' }),
      '/exercises': { body: exercisesPayload },
    });
    renderAt('/login', { user: null });
    await userEvent.type(screen.getByLabelText('Email'), EMAIL);
    await userEvent.type(screen.getByLabelText('Password'), PASSWORD);
    await userEvent.click(screen.getByRole('button', { name: 'Sign in' }));
    expect(await screen.findByRole('heading', { level: 1, name: /^capture$/i })).toBeInTheDocument();

    const [, init] = fetchMock.mock.calls.find(([url]) => String(url).endsWith('/auth/login'))!;
    expect(init?.method).toBe('POST');
    expect(JSON.parse(String(init?.body))).toEqual({ login: EMAIL, password: PASSWORD });
  });

  it('says so when the service cannot be reached, instead of claiming the password is wrong', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')));
    renderAt('/login', { user: null });
    await userEvent.type(screen.getByLabelText('Email'), EMAIL);
    await userEvent.type(screen.getByLabelText('Password'), PASSWORD);
    await userEvent.click(screen.getByRole('button', { name: 'Sign in' }));
    expect(await screen.findByText(/service could not be reached/i)).toBeInTheDocument();
    expect(screen.queryByText('Email or password is incorrect.')).not.toBeInTheDocument();
  });

  it('shows a server error, not a network outage, for an HTTP 503 response', async () => {
    mockFetchRoutes({
      '/auth/login': {
        status: 503,
        body: {
          error: { code: 'SERVICE_UNAVAILABLE', message: 'Try again shortly.' },
          request_id: 'req-503',
        },
      },
    });
    renderAt('/login', { user: null });
    await userEvent.type(screen.getByLabelText('Email'), EMAIL);
    await userEvent.type(screen.getByLabelText('Password'), PASSWORD);
    await userEvent.click(screen.getByRole('button', { name: 'Sign in' }));
    const alert = await screen.findByRole('alert');
    expect(alert).toHaveTextContent(/HTTP 503/);
    expect(alert).toHaveTextContent('Try again shortly.');
    expect(alert).toHaveTextContent('req-503');
    expect(screen.queryByText(/service could not be reached/i)).not.toBeInTheDocument();
    expect(screen.queryByText('Email or password is incorrect.')).not.toBeInTheDocument();
  });

  it('restores an existing server session on load', async () => {
    mockFetchRoutes({
      '/auth/me': ok({ pseudonym: 'trainee-demo', role: 'TRAINEE' }),
      '/exercises': { body: exercisesPayload },
    });
    renderAt('/exercises', { restore: true });
    expect(await screen.findByRole('heading', { level: 1, name: /^capture$/i })).toBeInTheDocument();
  });

  it('sends a visitor with no server session to the login page', async () => {
    mockFetchRoutes({ '/auth/me': unauthenticated });
    renderAt('/exercises', { restore: true });
    expect(await screen.findByRole('heading', { level: 1, name: 'Sign in' })).toBeInTheDocument();
  });

  it('shows and hides the password with the eye button', async () => {
    renderAt('/login', { user: null });
    const field = screen.getByLabelText('Password');
    expect(field).toHaveAttribute('type', 'password');
    await userEvent.click(screen.getByRole('button', { name: 'Show password' }));
    expect(field).toHaveAttribute('type', 'text');
    await userEvent.click(screen.getByRole('button', { name: 'Hide password' }));
    expect(field).toHaveAttribute('type', 'password');
  });
});

describe('create account', () => {
  it('validates the form, shows the strength hint only while typing, and sends the user back to sign in', async () => {
    renderAt('/login', { user: null });
    await userEvent.click(screen.getByRole('button', { name: 'Create account' }));
    expect(await screen.findByRole('heading', { level: 1, name: 'Create account' })).toBeInTheDocument();
    expect(screen.queryByText(/password$/i, { selector: 'p' })).not.toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: 'Create account' }));
    expect(await screen.findByText('Enter a display name.')).toBeInTheDocument();
    expect(screen.getByText('Please confirm to continue.')).toBeInTheDocument();

    await userEvent.type(screen.getByLabelText('Display name'), 'Alex');
    await userEvent.type(screen.getByLabelText('Email'), 'alex@example.com');
    await userEvent.type(screen.getByLabelText('Password'), 'Passw0rd!x');
    expect(screen.getByText('Strong password')).toBeInTheDocument();
    await userEvent.type(screen.getByLabelText('Confirm password'), 'Passw0rd!x');
    await userEvent.click(screen.getByRole('checkbox'));
    await userEvent.click(screen.getByRole('button', { name: 'Create account' }));

    expect(await screen.findByRole('heading', { level: 1, name: 'Sign in' })).toBeInTheDocument();
    expect(screen.getByLabelText('Email')).toHaveValue('alex@example.com');
    expect(screen.getByRole('status')).toHaveTextContent(/provisioned by your supervisor/i);
    expect(screen.getByRole('status')).not.toHaveTextContent(/demo/i);
  });
});

describe('account menu', () => {
  it('opens from the avatar, offers Settings and Sign out, and signs out', async () => {
    const fetchMock = mockFetchRoutes({
      '/exercises': { body: exercisesPayload },
      '/auth/logout': ok({ logged_out: true }),
    });
    renderAt('/');
    const trigger = screen.getByRole('button', { name: /account menu for demo user/i });
    await userEvent.click(trigger);
    const menu = await screen.findByRole('menu', { name: 'Account' });
    expect(within(menu).getByRole('menuitem', { name: 'Settings' })).toBeInTheDocument();
    await userEvent.click(within(menu).getByRole('menuitem', { name: 'Sign out' }));
    expect(await screen.findByRole('heading', { level: 1, name: 'Sign in' })).toBeInTheDocument();
    expect(fetchMock.mock.calls.some(([url]) => String(url).endsWith('/auth/logout'))).toBe(true);
  });

  it('warns when the server could not end the session, and retries sign-out', async () => {
    let logoutCalls = 0;
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        if (!String(input).endsWith('/auth/logout')) throw new Error(`Unexpected fetch ${String(input)}`);
        logoutCalls += 1;
        const failing = logoutCalls === 1;
        return new Response(
          JSON.stringify(
            failing
              ? { error: { code: 'INTERNAL', message: 'Server error.' }, request_id: 'req-out' }
              : { data: { logged_out: true }, request_id: 'ok' },
          ),
          { status: failing ? 500 : 200, headers: { 'Content-Type': 'application/json' } },
        );
      }),
    );
    renderAt('/');
    await userEvent.click(screen.getByRole('button', { name: /account menu for demo user/i }));
    const menu = await screen.findByRole('menu', { name: 'Account' });
    await userEvent.click(within(menu).getByRole('menuitem', { name: 'Sign out' }));

    expect(await screen.findByRole('heading', { level: 1, name: 'Sign in' })).toBeInTheDocument();
    const alert = await screen.findByRole('alert');
    expect(alert).toHaveTextContent(/could not end your session/i);
    expect(alert).toHaveTextContent('req-out');

    await userEvent.click(screen.getByRole('button', { name: 'Retry sign-out' }));
    await waitFor(() => expect(screen.queryByRole('alert')).not.toBeInTheDocument());
    expect(logoutCalls).toBe(2);
  });
});

describe('auth transitions', () => {
  it('waits for a pending sign-out before a new sign-in reaches the server, then clears the warning', async () => {
    const order: string[] = [];
    let releaseLogout: () => void = () => undefined;
    const logoutGate = new Promise<void>((resolve) => {
      releaseLogout = resolve;
    });
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        const json = (body: unknown, status = 200) =>
          new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });
        if (url.endsWith('/auth/logout')) {
          order.push('logout:start');
          await logoutGate;
          order.push('logout:end');
          return json({ error: { code: 'INTERNAL', message: 'Server error.' }, request_id: 'req-x' }, 500);
        }
        if (url.endsWith('/auth/login')) {
          order.push('login');
          return json({ data: { pseudonym: 'trainee-demo', role: 'TRAINEE' }, request_id: 'ok' });
        }
        if (url.endsWith('/exercises')) return json(exercisesPayload);
        throw new Error(`Unexpected fetch ${url}`);
      }),
    );
    renderAt('/');
    await userEvent.click(screen.getByRole('button', { name: /account menu for demo user/i }));
    await userEvent.click(
      within(await screen.findByRole('menu', { name: 'Account' })).getByRole('menuitem', {
        name: 'Sign out',
      }),
    );
    expect(await screen.findByRole('heading', { level: 1, name: 'Sign in' })).toBeInTheDocument();

    await userEvent.type(screen.getByLabelText('Email'), EMAIL);
    await userEvent.type(screen.getByLabelText('Password'), PASSWORD);
    await userEvent.click(screen.getByRole('button', { name: 'Sign in' }));
    // The login must not be sent while the logout is still in flight.
    expect(order).toEqual(['logout:start']);

    releaseLogout();
    expect(await screen.findByRole('heading', { level: 1, name: /^capture$/i })).toBeInTheDocument();
    expect(order).toEqual(['logout:start', 'logout:end', 'login']);
    // The failed logout belonged to the old session: no stale warning once signed in again.
    expect(screen.queryByText(/could not end your session/i)).not.toBeInTheDocument();
  });
});

describe('auth transitions and the capture hand-off', () => {
  const json = (body: unknown, status = 200) =>
    new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });
  const fail500 = () =>
    json({ error: { code: 'INTERNAL', message: 'Logout failed.' }, request_id: 'r' }, 500);

  it('signs in through /auth/login, loads an approved API reference and reaches Camera and Record', async () => {
    mockFetchRoutes({
      '/auth/login': ok({ pseudonym: 'trainee-demo', role: 'TRAINEE' }),
      '/exercises': { body: exercisesPayload },
      '/references?exercise_id=FORWARD_ARM_RAISE': referenceEnvelope([referenceRow()]),
    });
    renderAt('/login', { user: null });
    await userEvent.type(screen.getByLabelText('Email'), EMAIL);
    await userEvent.type(screen.getByLabelText('Password'), PASSWORD);
    await userEvent.click(screen.getByRole('button', { name: 'Sign in' }));
    await userEvent.click(await screen.findByRole('button', { name: /forward arm raise/i }));
    await userEvent.click(screen.getByRole('button', { name: /continue/i }));
    await userEvent.click(await screen.findByRole('button', { name: /forward raise, slow/i }));
    await userEvent.click(screen.getByRole('button', { name: /continue/i }));
    await userEvent.click(screen.getByRole('checkbox', { name: /no video is saved/i }));
    await userEvent.click(screen.getByRole('button', { name: /continue/i }));
    // Recording unlocks once the camera is live; here only the reference and privacy steps are done.
    expect(screen.getByRole('button', { name: /start recording/i })).toBeDisabled();
  });

  it('restores the session through /auth/me and then offers the API references', async () => {
    mockFetchRoutes({
      '/auth/me': ok({ pseudonym: 'trainee-demo', role: 'TRAINEE' }),
      '/exercises': { body: exercisesPayload },
      '/references?exercise_id=FORWARD_ARM_RAISE': referenceEnvelope([referenceRow()]),
    });
    renderAt('/exercises', { restore: true });
    await userEvent.click(await screen.findByRole('button', { name: /forward arm raise/i }));
    await userEvent.click(screen.getByRole('button', { name: /continue/i }));
    expect(await screen.findByRole('button', { name: /forward raise, slow/i })).toBeInTheDocument();
  });

  it('does not let a delayed /auth/me answer overwrite a sign-in made meanwhile', async () => {
    let answerMe: (response: Response) => void = () => undefined;
    vi.stubGlobal(
      'fetch',
      vi.fn((input: RequestInfo | URL) => {
        const url = String(input);
        if (url.endsWith('/auth/me'))
          return new Promise<Response>((resolve) => {
            answerMe = resolve;
          });
        if (url.endsWith('/auth/login'))
          return Promise.resolve(json(ok({ pseudonym: 'trainee-demo', role: 'TRAINEE' }).body));
        if (url.endsWith('/exercises')) return Promise.resolve(json(exercisesPayload));
        return Promise.reject(new Error(`Unexpected fetch ${url}`));
      }),
    );
    renderAt('/login', { restore: true });
    await userEvent.type(screen.getByLabelText('Email'), EMAIL);
    await userEvent.type(screen.getByLabelText('Password'), PASSWORD);
    await userEvent.click(screen.getByRole('button', { name: 'Sign in' }));
    expect(await screen.findByRole('heading', { level: 1, name: /^capture$/i })).toBeInTheDocument();

    // The restore result arrives late and says "signed out"; it must be ignored.
    answerMe(json({ data: null, request_id: 'x' }, 200));
    await new Promise((resolve) => setTimeout(resolve, 20));
    expect(screen.getByRole('heading', { level: 1, name: /^capture$/i })).toBeInTheDocument();
  });

  it('does not let a retry of an old failed logout end a session started afterwards', async () => {
    const logoutCalls: number[] = [];
    let releaseLogin: (response: Response) => void = () => undefined;
    vi.stubGlobal(
      'fetch',
      vi.fn((input: RequestInfo | URL) => {
        const url = String(input);
        if (url.endsWith('/auth/logout')) {
          logoutCalls.push(Date.now());
          return Promise.resolve(fail500());
        }
        if (url.endsWith('/auth/login')) {
          return new Promise<Response>((resolve) => {
            releaseLogin = resolve;
          });
        }
        if (url.endsWith('/exercises')) return Promise.resolve(json(exercisesPayload));
        return Promise.reject(new Error(`Unexpected fetch ${url}`));
      }),
    );
    renderAt('/');
    const signIn = async () => {
      await userEvent.type(screen.getByLabelText('Email'), EMAIL);
      await userEvent.type(screen.getByLabelText('Password'), PASSWORD);
      await userEvent.click(screen.getByRole('button', { name: 'Sign in' }));
    };
    await userEvent.click(screen.getByRole('button', { name: /account menu for demo user/i }));
    await userEvent.click(
      within(await screen.findByRole('menu', { name: 'Account' })).getByRole('menuitem', {
        name: 'Sign out',
      }),
    );
    const retry = await screen.findByRole('button', { name: 'Retry sign-out' });
    expect(logoutCalls).toHaveLength(1);

    // Start a new sign-in whose answer is delayed: Retry must be unavailable meanwhile.
    await signIn();
    expect(screen.getByRole('button', { name: 'Retry sign-out' })).toBeDisabled();
    expect(retry).toBeDisabled();
    releaseLogin(json(ok({ pseudonym: 'trainee-demo', role: 'TRAINEE' }).body));
    await screen.findByRole('heading', { level: 1, name: /^capture$/i });
    expect(logoutCalls).toHaveLength(1); // the old retry never reached the server
  });
});
