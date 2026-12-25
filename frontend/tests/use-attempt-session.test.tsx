import { act, renderHook, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { useAttemptSession, type AttemptInput } from '../src/features/capture/useAttemptSession';

const input: AttemptInput = {
  referenceId: 'ref-1',
  referenceRevision: 2,
  exerciseId: 'FORWARD_ARM_RAISE',
  versions: { pipeline_version: 'p1', framing_revision: 'f1', coordinate_version: 'c1' },
  frames: [{ frame_index: 0, t_ms: 0, detected: false, landmarks: [], capture_issue: 'POSE_NOT_DETECTED' }],
};

const view = (status: string) => ({
  binding: {
    session_id: 's-1',
    analysis_id: 'a-1',
    reference_id: 'ref-1',
    reference_revision: 2,
    exercise_id: 'FORWARD_ARM_RAISE',
  },
  status,
  created_at: '2026-12-17T00:00:00Z',
});

type Call = { method: string; path: string; body: unknown };

/** Fake API. `failures` lists "METHOD path" calls that fail once with a network error before succeeding. */
function fakeApi(failures: string[] = [], analyseStatus = 'ANALYSED') {
  const calls: Call[] = [];
  const pending = new Set(failures);
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url: RequestInfo | URL, init?: RequestInit) => {
      const path = String(url).replace('/api/v1', '');
      const method = init?.method ?? 'GET';
      calls.push({ method, path, body: init?.body ? JSON.parse(String(init.body)) : undefined });
      const key = `${method} ${path}`;
      if (pending.delete(key)) throw new TypeError('Failed to fetch');
      let data: unknown;
      if (key === 'POST /sessions') data = { session_id: 's-1', status: 'CREATED' };
      else if (path.endsWith('/analyse')) data = view(analyseStatus);
      else if (path.endsWith('/save')) data = view('SAVED');
      else data = { session_id: 's-1', deleted: true };
      return new Response(JSON.stringify({ data, request_id: 'r' }), {
        status: path === '/sessions' ? 201 : 200,
        headers: { 'Content-Type': 'application/json' },
      });
    }),
  );
  return calls;
}

afterEach(() => vi.unstubAllGlobals());

describe('useAttemptSession', () => {
  it('creates a session, analyses, then saves', async () => {
    const calls = fakeApi();
    const { result } = renderHook(() => useAttemptSession());
    await act(() => result.current.submit(input));
    expect(result.current.state).toMatchObject({ phase: 'analysed', session: { status: 'ANALYSED' } });
    await act(() => result.current.save());
    expect(result.current.state).toMatchObject({ phase: 'saved', session: { status: 'SAVED' } });
    expect(calls.map((c) => `${c.method} ${c.path}`)).toEqual([
      'POST /sessions',
      'POST /sessions/s-1/analyse',
      'POST /sessions/s-1/save',
    ]);
  });

  it.each(['UNASSESSABLE', 'ANALYSIS_INCOMPLETE'])(
    'does not offer or send a save when the server status is %s',
    async (status) => {
      const calls = fakeApi([], status);
      const { result } = renderHook(() => useAttemptSession());
      await act(() => result.current.submit(input));
      expect(result.current.state).toMatchObject({ phase: 'not_saveable', session: { status } });

      await act(() => result.current.save());
      expect(result.current.state).toMatchObject({
        phase: 'failed',
        failedDuring: 'save',
        error: { code: 'NOT_SAVEABLE' },
      });
      expect(calls.some((c) => c.path.endsWith('/save'))).toBe(false);
    },
  );

  it('retries a failed analyse with the same session and the same idempotency keys', async () => {
    const calls = fakeApi(['POST /sessions/s-1/analyse']);
    const { result } = renderHook(() => useAttemptSession());
    await act(() => result.current.submit(input));
    expect(result.current.state).toMatchObject({ phase: 'failed', failedDuring: 'submit' });
    expect(result.current.state.error).toMatchObject({ code: 'NETWORK_UNAVAILABLE' });

    await act(() => result.current.submit(input));
    await waitFor(() => expect(result.current.state.phase).toBe('analysed'));

    const creates = calls.filter((c) => c.path === '/sessions');
    const analyses = calls.filter((c) => c.path.endsWith('/analyse'));
    expect(creates).toHaveLength(1);
    expect(analyses).toHaveLength(2);
    expect((analyses[0].body as { idempotency_key: string }).idempotency_key).toBe(
      (analyses[1].body as { idempotency_key: string }).idempotency_key,
    );
  });

  it('ignores a second submit while one is running', async () => {
    const calls = fakeApi();
    const { result } = renderHook(() => useAttemptSession());
    await act(async () => {
      void result.current.submit(input);
      void result.current.submit(input);
    });
    await waitFor(() => expect(result.current.state.phase).toBe('analysed'));
    expect(calls.filter((c) => c.path === '/sessions')).toHaveLength(1);
  });

  it('uses new keys and a new session after a retake', async () => {
    const calls = fakeApi();
    const { result } = renderHook(() => useAttemptSession());
    await act(() => result.current.submit(input));
    await act(() => result.current.retake());
    expect(result.current.state.phase).toBe('idle');
    // The unsaved first attempt is removed from the server, not orphaned.
    expect(calls.some((c) => c.method === 'DELETE' && c.path === '/sessions/s-1')).toBe(true);
    await act(() => result.current.submit(input));
    const keys = calls
      .filter((c) => c.path === '/sessions')
      .map((c) => (c.body as { idempotency_key: string }).idempotency_key);
    expect(keys).toHaveLength(2);
    expect(keys[0]).not.toBe(keys[1]);
  });

  it('keeps a saved session on retake and deletes an unsaved one when the screen unmounts', async () => {
    const calls = fakeApi();
    const first = renderHook(() => useAttemptSession());
    await act(() => first.result.current.submit(input));
    await act(() => first.result.current.save());
    await act(() => first.result.current.retake());
    expect(first.result.current.state.phase).toBe('idle');
    first.unmount();
    expect(calls.some((c) => c.method === 'DELETE')).toBe(false);

    const second = renderHook(() => useAttemptSession());
    await act(() => second.result.current.submit(input));
    second.unmount();
    expect(calls.some((c) => c.method === 'DELETE' && c.path === '/sessions/s-1')).toBe(true);
  });

  it('deletes the session on discard', async () => {
    const calls = fakeApi();
    const { result } = renderHook(() => useAttemptSession());
    await act(() => result.current.submit(input));
    await act(() => result.current.discard());
    expect(result.current.state.phase).toBe('deleted');
    expect(calls.at(-1)).toMatchObject({ method: 'DELETE', path: '/sessions/s-1' });
  });

  it('reports a recording that is too long without calling the server', async () => {
    const calls = fakeApi();
    const frames = Array.from({ length: 1201 }, (_, i) => ({
      frame_index: i,
      t_ms: i,
      detected: false,
      landmarks: [],
      capture_issue: null,
    }));
    const { result } = renderHook(() => useAttemptSession());
    await act(() => result.current.submit({ ...input, frames }));
    expect(result.current.state).toMatchObject({ phase: 'failed', failedDuring: 'submit' });
    expect(calls).toHaveLength(0);
  });
});
