import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { Link, MemoryRouter, Route, Routes } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { AuthProvider, useAuth } from '../src/features/auth';
import { demoUser } from './utils';
import MotionMirrorPage from '../src/features/replay/MotionMirrorPage';
import { fixture, projection } from './poc/sharedAnalysisFixture';

// Test-only responses simulate the server contract. No camera or persistence is used.
function responses(id: string) {
  const replay = fixture();
  replay.data.binding.session_id = id;
  replay.data.prepared.binding = { ...replay.data.binding };
  return {
    session: {
      data: { binding: replay.data.binding, status: 'SAVED', created_at: '2026-12-17T12:00:00Z' },
      request_id: null,
    },
    replay,
  };
}
function json(value: unknown, status = 200) {
  return new Response(JSON.stringify(value), { status, headers: { 'Content-Type': 'application/json' } });
}
function AuthControls() {
  const { signOut, signIn } = useAuth();
  return (
    <>
      <button onClick={signOut}>Sign out</button>
      <button onClick={() => signIn('supervisor@rehaverse.local', 'demo1234')}>Switch user</button>
    </>
  );
}
function mount(url: string) {
  return render(
    <AuthProvider initialUser={demoUser}>
      <MemoryRouter initialEntries={[url]}>
        <AuthControls />
        <Link to="/motion-mirror?sessionId=second">Second session</Link>
        <Routes>
          <Route path="/motion-mirror" element={<MotionMirrorPage projection={projection} />} />
        </Routes>
      </MemoryRouter>
    </AuthProvider>,
  );
}

describe('saved replay API consumer with isolated HTTP doubles', () => {
  it('restores a deep link on remount using the canonical session and replay endpoints', async () => {
    const fetcher = vi.fn(async (url: string) => {
      const data = responses('first');
      return json(url.endsWith('/replay') ? data.replay : data.session);
    });
    vi.stubGlobal('fetch', fetcher);
    const first = mount('/motion-mirror?sessionId=first');
    expect(await screen.findByRole('heading', { name: 'Forward arm raise' })).toBeInTheDocument();
    expect(fetcher.mock.calls.map(([url]) => url)).toEqual([
      '/api/v1/sessions/first',
      '/api/v1/sessions/first/replay',
    ]);
    first.unmount();
    mount('/motion-mirror?sessionId=first');
    expect(await screen.findByRole('tab', { name: 'Original timing' })).toBeInTheDocument();
    expect(fetcher).toHaveBeenCalledTimes(4);
    expect(localStorage.length).toBe(0);
  });
  it.each([
    [401, 'Sign-in required'],
    [403, 'Permission denied'],
    [404, 'resource unavailable'],
    [409, 'revision changed'],
    [422, 'requested replay is invalid'],
    [503, 'service is unavailable'],
  ])('clears replay on HTTP %i', async (status, message) => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string) => {
        if (url.includes('/second'))
          return json({ error: { code: 'ERROR', message: 'private' }, request_id: null }, status);
        const data = responses('first');
        return json(url.endsWith('/replay') ? data.replay : data.session);
      }),
    );
    mount('/motion-mirror?sessionId=first');
    await screen.findByRole('tab', { name: 'Evidence' });
    fireEvent.click(screen.getByRole('link', { name: 'Second session' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(message);
    expect(screen.queryByRole('tab', { name: 'Evidence' })).not.toBeInTheDocument();
    expect(screen.queryByText('private')).not.toBeInTheDocument();
  });
  it.each(['json', 'envelope', 'binding', 'revision', 'exercise', 'version', 'network'] as const)(
    'rejects %s failures without rendering a player',
    async (failure) => {
      const data = responses('first');
      if (failure === 'binding') data.replay.data.binding.session_id = 'other';
      if (failure === 'revision') data.replay.data.binding.reference_revision = 99;
      if (failure === 'exercise') data.replay.data.binding.exercise_id = 'SHOULDER_ABDUCTION';
      vi.stubGlobal(
        'fetch',
        vi.fn(async (url: string) => {
          if (!url.endsWith('/replay')) return json(data.session);
          if (failure === 'network') throw new TypeError('offline');
          if (failure === 'json') return new Response('{', { status: 200 });
          if (failure === 'envelope') return json({ data: data.replay.data });
          if (failure === 'version') {
            const bad = structuredClone(data.replay);
            (bad.data.attempt as { schema_version: string }).schema_version = '2.0';
            return json(bad);
          }
          return json(data.replay);
        }),
      );
      mount('/motion-mirror?sessionId=first');
      expect(await screen.findByRole('alert')).toBeInTheDocument();
      expect(screen.queryByRole('tab', { name: 'Evidence' })).not.toBeInTheDocument();
    },
  );
  it('aborts obsolete requests and ignores late responses after switching', async () => {
    let finish!: (value: Response) => void;
    let oldSignal: AbortSignal | undefined;
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string, init: RequestInit) => {
        if (url.endsWith('/first/replay')) {
          oldSignal = init.signal as AbortSignal;
          return new Promise<Response>((resolve) => {
            finish = resolve;
          });
        }
        const id = url.includes('/second') ? 'second' : 'first';
        const data = responses(id);
        return json(url.endsWith('/replay') ? data.replay : data.session);
      }),
    );
    mount('/motion-mirror?sessionId=first');
    await waitFor(() => expect(finish).toBeDefined());
    fireEvent.click(screen.getByRole('link', { name: 'Second session' }));
    await screen.findByRole('tab', { name: 'Evidence' });
    expect(oldSignal?.aborted).toBe(true);
    await act(async () => finish(json(responses('first').replay)));
    expect(screen.getByText(/Session second/)).toBeInTheDocument();
    expect(screen.queryByText(/Session first/)).not.toBeInTheDocument();
  });
  it('clears content on logout and reloads for a different user', async () => {
    const fetcher = vi.fn(async (url: string) => {
      // Sign-in and sign-out now call the auth API; only replay reads are counted below.
      if (url.endsWith('/auth/logout')) return json({ data: { logged_out: true }, request_id: 'r' });
      if (url.endsWith('/auth/login'))
        return json({ data: { pseudonym: 'supervisor-demo', role: 'SUPERVISOR' }, request_id: 'r' });
      const data = responses('first');
      return json(url.endsWith('/replay') ? data.replay : data.session);
    });
    vi.stubGlobal('fetch', fetcher);
    mount('/motion-mirror?sessionId=first');
    await screen.findByRole('tab', { name: 'Evidence' });
    fireEvent.click(screen.getByRole('button', { name: 'Sign out' }));
    expect(screen.getByRole('alert')).toHaveTextContent('Sign-in required');
    expect(screen.queryByRole('tab', { name: 'Evidence' })).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Switch user' }));
    await screen.findByRole('tab', { name: 'Evidence' });
    const replayReads = fetcher.mock.calls.filter(([url]) => !String(url).includes('/auth/'));
    expect(replayReads).toHaveLength(4);
  });
  it('aborts an in-flight request on logout and ignores its late response', async () => {
    let finish!: (value: Response) => void;
    let pendingSignal: AbortSignal | undefined;
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string, init: RequestInit) => {
        if (url.endsWith('/replay')) {
          pendingSignal = init.signal as AbortSignal;
          return new Promise<Response>((resolve) => {
            finish = resolve;
          });
        }
        return json(responses('first').session);
      }),
    );
    mount('/motion-mirror?sessionId=first');
    await waitFor(() => expect(finish).toBeDefined());
    fireEvent.click(screen.getByRole('button', { name: 'Sign out' }));
    expect(pendingSignal?.aborted).toBe(true);
    await act(async () => finish(json(responses('first').replay)));
    expect(screen.getByRole('alert')).toHaveTextContent('Sign-in required');
    expect(screen.queryByRole('tab', { name: 'Evidence' })).not.toBeInTheDocument();
  });
  it.each(['ANALYSIS_INCOMPLETE', 'UNASSESSABLE', 'ANALYSED'] as const)(
    'does not fetch replay for a %s session',
    async (status) => {
      const data = responses('first');
      const fetcher = vi.fn(async () => json({ ...data.session, data: { ...data.session.data, status } }));
      vi.stubGlobal('fetch', fetcher);
      mount('/motion-mirror?sessionId=first');
      expect(await screen.findByRole('alert')).toHaveTextContent('Analysis is incomplete');
      expect(fetcher).toHaveBeenCalledTimes(1);
    },
  );
  it('keeps missing alignment and incomplete analysis explicit', async () => {
    const data = responses('first');
    data.replay.data.alignment = {
      ...data.replay.data.alignment,
      status: 'UNAVAILABLE',
      pairs: [],
      raw_cost_deg: null,
      mean_cost_deg: null,
      reason_codes: ['UNAVAILABLE'],
    };
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string) => json(url.endsWith('/replay') ? data.replay : data.session)),
    );
    mount('/motion-mirror?sessionId=first');
    expect(await screen.findByText('Incomplete analysis')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('tab', { name: 'DTW-aligned phase' }));
    expect(screen.getByRole('alert')).toHaveTextContent('Aligned replay unavailable');
  });
});
