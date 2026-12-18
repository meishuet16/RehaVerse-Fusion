import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { AuthProvider } from '../src/features/auth';
import { demoUser } from './utils';
import { CompletedAnalysisReplayAction } from '../src/features/capture';
import MotionMirrorPage from '../src/features/replay/MotionMirrorPage';
import { motionMirrorReturnPath } from '../src/features/replay/lib/motionMirrorRoute';
import SessionsPage from '../src/features/sessions/SessionsPage';
import { fixture } from './poc/sharedAnalysisFixture';

const binding = fixture().data.binding;
const session = {
  binding: { ...binding, session_id: 'session & 1' },
  status: 'SAVED',
  created_at: '2026-12-17T12:00:00Z',
};
const response = (data: unknown, status = 200) =>
  new Response(JSON.stringify(data), { status, headers: { 'Content-Type': 'application/json' } });

function mount(start: string, capture = false) {
  return render(
    <AuthProvider initialUser={demoUser}>
      <MemoryRouter initialEntries={[start]}>
        <Routes>
          <Route path="/sessions" element={<SessionsPage />} />
          {capture && (
            <Route
              path="/exercises"
              element={<CompletedAnalysisReplayAction savedSessionId="session & 1" />}
            />
          )}
          <Route path="/motion-mirror" element={<MotionMirrorPage />} />
        </Routes>
      </MemoryRouter>
    </AuthProvider>,
  );
}

afterEach(() => vi.unstubAllGlobals());

describe('Phase 11B-1 navigation', () => {
  it('opens the selected saved session and returns to the list', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string) =>
        url === '/api/v1/sessions'
          ? response({ data: [session], request_id: null })
          : response({ error: { code: 'NOT_FOUND', message: 'Unavailable' }, request_id: null }, 404),
      ),
    );
    mount('/sessions');
    const link = await screen.findByRole('link', { name: 'View MotionMirror' });
    expect(link).toHaveAttribute('href', '/motion-mirror?sessionId=session%20%26%201');
    fireEvent.click(link);
    expect(await screen.findByRole('heading', { name: 'MotionMirror' })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('link', { name: 'Back to previous view' }));
    expect(await screen.findByRole('heading', { name: 'My Sessions' })).toBeInTheDocument();
  });

  it('uses the saved ID from a completed analysis and preserves the capture return location', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => response({}, 404)),
    );
    mount('/exercises', true);
    fireEvent.click(screen.getByRole('link', { name: 'View MotionMirror' }));
    expect(await screen.findByRole('heading', { name: 'MotionMirror' })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('link', { name: 'Back to previous view' }));
    expect(screen.getByRole('link', { name: 'View MotionMirror' })).toBeInTheDocument();
  });

  it('does not enable a replay without a saved ID', () => {
    render(
      <MemoryRouter>
        <CompletedAnalysisReplayAction />
      </MemoryRouter>,
    );
    expect(screen.getByRole('button', { name: 'View MotionMirror' })).toBeDisabled();
    expect(screen.queryByRole('link')).not.toBeInTheDocument();
  });

  it.each([401, 403, 404])('does not expose sessions after access failure %i', async (status) => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => response({}, status)),
    );
    mount('/sessions');
    expect(await screen.findByRole('alert')).toHaveTextContent('access');
    expect(screen.queryByRole('link', { name: 'View MotionMirror' })).not.toBeInTheDocument();
  });

  it('rejects duplicate or malformed sessions and retries safely', async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValueOnce(response({ data: [session, session], request_id: null }))
      .mockResolvedValueOnce(response({ data: [session], request_id: null }));
    vi.stubGlobal('fetch', fetcher);
    mount('/sessions');
    expect(await screen.findByRole('alert')).toHaveTextContent('could not be loaded');
    fireEvent.click(screen.getByRole('button', { name: 'Retry' }));
    expect(await screen.findByRole('link', { name: 'View MotionMirror' })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('tab', { name: 'Reviewed' }));
    expect(screen.getByRole('status')).toHaveTextContent('Review status is unavailable');
  });

  it('aborts a pending list request on unmount', async () => {
    let signal: AbortSignal | undefined;
    let finish!: (r: Response) => void;
    vi.stubGlobal(
      'fetch',
      vi.fn((_url: string, init: RequestInit) => {
        signal = init.signal as AbortSignal;
        return new Promise<Response>((resolve) => {
          finish = resolve;
        });
      }),
    );
    const page = mount('/sessions');
    await waitFor(() => expect(signal).toBeDefined());
    page.unmount();
    expect(signal?.aborted).toBe(true);
    await act(async () => finish(response({ data: [session], request_id: null })));
  });

  it('rejects unsafe return locations', () => {
    for (const value of ['https://example.com', '//example.com', '/\\\\example.com', '/settings'])
      expect(motionMirrorReturnPath({ motionMirrorReturnTo: value })).toBeNull();
    expect(motionMirrorReturnPath({ motionMirrorReturnTo: '/supervisor?tab=reviews&sessionId=a' })).toBe(
      '/supervisor?tab=reviews&sessionId=a',
    );
  });
});
