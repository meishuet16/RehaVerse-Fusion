import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, useLocation } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { AuthProvider, supervisorUser, useAuth } from '../src/features/auth';
import { SupervisorWorkspace } from '../src/features/review/SupervisorWorkspacePage';
import { fixture, projection } from './poc/sharedAnalysisFixture';

// Isolated HTTP doubles. No production authentication or storage is simulated.
function server() {
  const analyses = new Map<string, ReturnType<typeof fixture>>();
  const histories = new Map<
    string,
    {
      binding: ReturnType<typeof fixture>['data']['binding'];
      revision: number;
      original_statements: ReturnType<typeof fixture>['data']['statements'];
      events: Record<string, unknown>[];
    }
  >();
  for (const id of ['first', 'second']) {
    const a = fixture();
    a.data.binding.session_id = id;
    a.data.binding.analysis_id = 'analysis-' + id;
    a.data.prepared.binding = { ...a.data.binding };
    a.data.reference.source = 'CAMERA';
    a.data.attempt.source = 'CAMERA';
    analyses.set(id, a);
    histories.set(id, {
      binding: a.data.binding,
      revision: 0,
      original_statements: a.data.statements,
      events: [],
    });
  }
  const posts: Record<string, unknown>[] = [];
  const state = {
    failure: '' as string,
    delay: null as
      null | ((url: string, signal: AbortSignal, init: RequestInit) => Promise<Response> | undefined),
  };
  const json = (data: unknown, status = 200) =>
    new Response(JSON.stringify(data), { status, headers: { 'Content-Type': 'application/json' } });
  const envelope = (data: unknown) => json({ data, request_id: null });
  const error = (status: number) =>
    json({ error: { code: 'CONFLICT', message: 'private' }, request_id: null }, status);
  const session = (id: string) => ({
    binding: analyses.get(id)!.data.binding,
    status: 'SAVED',
    created_at: '2026-12-17T12:00:00Z',
  });
  const event = (id: string, body: Record<string, unknown>) => ({
    event_id: 'event-' + (histories.get(id)!.revision + 1),
    binding: analyses.get(id)!.data.binding,
    revision: histories.get(id)!.revision + 1,
    created_at: '2026-12-17T12:00:00Z',
    action: body.action,
    statement_id: body.statement_id,
    text: body.text,
    reason: body.reason,
    reviewer_pseudonym: 'Test reviewer',
    supersedes_id: body.supersedes_id,
  });
  const fetcher = vi.fn(async (url: string, init: RequestInit) => {
    const delayed = state.delay?.(url, init.signal as AbortSignal, init);
    if (delayed) return delayed;
    if (state.failure === 'network') throw new TypeError('offline');
    if (state.failure === 'denied') return error(403);
    if (url === '/api/v1/sessions') return envelope(['first', 'second'].map(session));
    const match = url.match(/^\/api\/v1\/sessions\/([^/]+)(?:\/(replay|reviews))?$/);
    if (!match || !analyses.has(match[1])) return error(404);
    const [, id, part] = match;
    if (!part) return envelope(session(id));
    if (part === 'replay') return envelope(analyses.get(id)!.data);
    const history = histories.get(id)!;
    if (init.method !== 'POST') return envelope(history);
    const body = JSON.parse(String(init.body)) as Record<string, unknown>;
    posts.push(body);
    if (state.failure === 'post-network') throw new TypeError('offline');
    if (state.failure === 'post-denied') return error(403);
    if (state.failure === 'conflict') {
      const other = event(id, {
        action: 'NOTE',
        statement_id: null,
        text: 'Another review',
        reason: '',
        supersedes_id: null,
      });
      history.events.push(other);
      history.revision++;
      state.failure = '';
      return error(409);
    }
    const receipt = event(id, body);
    if (state.failure === 'bad-receipt')
      return envelope({ ...receipt, binding: { ...receipt.binding, reference_revision: 99 } });
    history.events.push(receipt);
    history.revision++;
    return envelope(receipt);
  });
  vi.stubGlobal('fetch', fetcher);
  return { fetcher, state, posts, histories, json, error };
}

function Controls() {
  const { signOut } = useAuth();
  const location = useLocation();
  return (
    <>
      <button onClick={signOut}>Sign out</button>
      <output>{location.search}</output>
    </>
  );
}
function mount(url = '/supervisor?tab=reviews') {
  return render(
    <AuthProvider initialUser={supervisorUser}>
      <MemoryRouter initialEntries={[url]}>
        <Controls />
        <SupervisorWorkspace projection={projection} />
      </MemoryRouter>
    </AuthProvider>,
  );
}
const fill = (text = 'A human note') =>
  fireEvent.change(screen.getByLabelText('Review text'), { target: { value: text } });
const send = () => fireEvent.submit(screen.getByRole('form', { name: 'Feedback review' }));

describe('shared v1 supervisor review workflow with isolated HTTP doubles', () => {
  it('renders the queue, restores a deep link and reuses MotionMirror with keyboard tabs', async () => {
    const api = server();
    mount('/supervisor?tab=reviews&sessionId=first');
    expect(await screen.findByRole('heading', { name: 'Saved session review' })).toBeInTheDocument();
    expect(screen.getByText('Review the supplied observation.')).toBeInTheDocument();
    expect(screen.getByText(/rule: R1/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Forward arm raise · first' })).toBeInTheDocument();
    const tab = screen.getByRole('tab', { name: 'MotionMirror' });
    screen.getByRole('tab', { name: 'Feedback and review' }).focus();
    fireEvent.keyDown(screen.getByRole('tab', { name: 'Feedback and review' }), { key: 'ArrowRight' });
    expect(tab).toHaveAttribute('aria-selected', 'true');
    expect(screen.getByRole('slider', { name: 'Playback position' })).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: 'DTW-aligned phase' })).toBeInTheDocument();
    expect(api.fetcher).toHaveBeenCalledWith('/api/v1/sessions/first/reviews', expect.anything());
    fireEvent.click(screen.getByRole('tab', { name: 'Reference approval' }));
    expect(screen.queryByRole('form', { name: 'Feedback review' })).not.toBeInTheDocument();
  });
  it('selects sessions through the URL and preserves originals across note, correction and dismissal', async () => {
    const api = server();
    mount();
    fireEvent.click(await screen.findByRole('button', { name: /Forward arm raise · first/ }));
    await screen.findByRole('form', { name: 'Feedback review' });
    expect(screen.getByText('?tab=reviews&sessionId=first')).toBeInTheDocument();
    fill();
    send();
    await screen.findByText('Review saved.');
    await waitFor(() => expect(screen.getByText('Human note — NOTE')).toBeInTheDocument());
    for (const action of ['CORRECT', 'DISMISS']) {
      fireEvent.change(screen.getByLabelText('Action'), { target: { value: action } });
      fireEvent.change(screen.getByLabelText('Statement'), { target: { value: 's1' } });
      if (action === 'CORRECT') fill('Corrected text');
      else fill('');
      fireEvent.change(screen.getByLabelText('Explanation'), { target: { value: 'Source checked' } });
      fireEvent.click(screen.getByRole('checkbox'));
      send();
      await screen.findByText('Human note — ' + action);
    }
    expect(api.posts.map((p) => p.action)).toEqual(['NOTE', 'CORRECT', 'DISMISS']);
    expect(api.posts.map((p) => p.expected_revision)).toEqual([0, 1, 2]);
    expect(api.posts[2].supersedes_id).toBe('event-2');
    expect(api.posts.every((p) => !('actor_id' in p) && !('role' in p))).toBe(true);
    expect(screen.getAllByText('Review the supplied observation.').length).toBeGreaterThan(0);
  });
  it('refreshes after conflict, retains the draft and requires explicit reconsideration', async () => {
    const api = server();
    mount('/supervisor?tab=reviews&sessionId=first');
    await screen.findByRole('form', { name: 'Feedback review' });
    fill('Draft to reconsider');
    api.state.failure = 'conflict';
    send();
    await screen.findByText('Human note — NOTE');
    expect(screen.getByLabelText('Review text')).toHaveValue('Draft to reconsider');
    expect(screen.getByRole('button', { name: 'Save review' })).toBeDisabled();
    fireEvent.click(await screen.findByRole('button', { name: 'I have reviewed the updated history' }));
    send();
    await screen.findByText('Review saved.');
    expect(api.posts[1].expected_revision).toBe(1);
    expect(api.posts[1].idempotency_key).not.toBe(api.posts[0].idempotency_key);
  });
  it('retains the same key after an uncertain network failure and rejects invalid receipts', async () => {
    const api = server();
    mount('/supervisor?tab=reviews&sessionId=first');
    await screen.findByRole('form', { name: 'Feedback review' });
    fill();
    api.state.failure = 'post-network';
    send();
    await screen.findByRole('alert');
    api.state.failure = 'bad-receipt';
    send();
    await waitFor(() => expect(api.posts).toHaveLength(2));
    expect(screen.queryByText('Review saved.')).not.toBeInTheDocument();
    api.state.failure = '';
    send();
    await screen.findByText('Review saved.');
    expect(new Set(api.posts.map((p) => p.idempotency_key)).size).toBe(1);
  });
  it('prevents repeated submissions while a review request is pending', async () => {
    const api = server();
    mount('/supervisor?tab=reviews&sessionId=first');
    await screen.findByRole('form', { name: 'Feedback review' });
    let finish!: (response: Response) => void;
    api.state.delay = (_url, _signal, init) => {
      if (init.method === 'POST')
        return new Promise((resolve) => {
          finish = resolve;
        });
    };
    fill();
    send();
    expect(screen.getByRole('button', { name: 'Saving…' })).toBeDisabled();
    send();
    expect(api.fetcher.mock.calls.filter(([, init]) => init.method === 'POST')).toHaveLength(1);
    await act(async () => finish(api.error(503)));
    expect(await screen.findByRole('alert')).toHaveTextContent('confirmation unavailable');
    expect(screen.getByLabelText('Review text')).toHaveValue('A human note');
  });
  it.each([401, 403, 404])('clears selected content when history access returns %i', async (status) => {
    const api = server();
    api.state.delay = (url) =>
      url.endsWith('/first/reviews') ? Promise.resolve(api.error(status)) : undefined;
    mount('/supervisor?tab=reviews&sessionId=first');
    await screen.findByText('Session review is unavailable or access was denied.');
    expect(screen.queryByRole('form', { name: 'Feedback review' })).not.toBeInTheDocument();
    expect(screen.queryByText('Review the supplied observation.')).not.toBeInTheDocument();
  });
  it('prevents stale content after switching and aborts on logout', async () => {
    const api = server();
    let finish!: (r: Response) => void;
    let signal: AbortSignal | undefined;
    api.state.delay = (url, s) => {
      if (url.endsWith('/first/reviews')) {
        signal = s;
        return new Promise((resolve) => {
          finish = resolve;
        });
      }
    };
    mount('/supervisor?tab=reviews&sessionId=first');
    await waitFor(() => expect(finish).toBeDefined());
    fireEvent.click(await screen.findByRole('button', { name: /Forward arm raise · second/ }));
    await screen.findByRole('form', { name: 'Feedback review' });
    expect(signal?.aborted).toBe(true);
    await act(async () => finish(api.error(403)));
    expect(screen.getByText(/Session second/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Sign out' }));
    expect(screen.queryByRole('form', { name: 'Feedback review' })).not.toBeInTheDocument();
    expect(screen.queryByText('Review the supplied observation.')).not.toBeInTheDocument();
  });
  it('clears protected content on denied submission and shows safe API errors', async () => {
    const api = server();
    mount('/supervisor?tab=reviews&sessionId=first');
    await screen.findByRole('form', { name: 'Feedback review' });
    fill();
    api.state.failure = 'post-denied';
    send();
    await waitFor(() =>
      expect(screen.queryByRole('form', { name: 'Feedback review' })).not.toBeInTheDocument(),
    );
    expect(screen.queryByText('Review the supplied observation.')).not.toBeInTheDocument();
    expect(screen.queryByText('private')).not.toBeInTheDocument();
  });
  it('shows an honest error when services are unavailable', async () => {
    const api = server();
    api.state.failure = 'network';
    mount('/supervisor?tab=reviews&sessionId=first');
    expect(
      (await screen.findAllByText('Session review could not be loaded. Try again.')).length,
    ).toBeGreaterThan(0);
    expect(screen.queryByRole('form')).not.toBeInTheDocument();
  });
});
