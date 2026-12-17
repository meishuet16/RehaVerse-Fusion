import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { MemoryRouter } from 'react-router-dom';
import { AuthProvider } from '../src/features/auth';
import SupervisorWorkspacePage from '../src/features/review';
import { SupervisorWorkspace } from '../src/features/review/SupervisorWorkspacePage';
import { ReviewPanel } from '../src/features/review/ReviewPanel';
import type { ReviewDraft, ReviewOutcome, ReviewView } from '../src/features/review/ReviewPanel';
import { ReviewQueuePanel } from '../src/features/review/ReviewQueuePanel';
import type { ReviewQueueState } from '../src/features/review/ReviewQueuePanel';
import { reviewIdentity } from '../src/features/review/lib/reviewView';
import { syntheticComparison, computedAlignment } from './poc/syntheticSketch';

const view: ReviewView = {
  sessionId: 'synthetic-10',
  analysisId: 'synthetic-analysis-10',
  referenceRevision: 2,
  revision: 0,
  canWrite: true,
  statements: [
    {
      id: 'statement-10',
      text: 'Synthetic automated statement',
      source: 'MEASURED',
      version: 'test-only-v1',
      uncertainty: 'Synthetic input; not assessed human motion',
      refs: [{ kind: 'feature', id: 'test-feature', field: 'pause', version: 'test-v1', resolved: false }],
    },
  ],
  history: [],
};
const receipt = (source = view): ReviewOutcome => ({
  ok: true,
  committed: {
    eventId: 'synthetic-committed',
    sessionId: source.sessionId,
    analysisId: source.analysisId,
    referenceRevision: source.referenceRevision,
    revision: source.revision + 1,
  },
});
const queue: ReviewQueueState = {
  kind: 'ready',
  sessions: [
    {
      id: view.sessionId,
      analysisId: view.analysisId,
      referenceRevision: 2,
      label: 'Synthetic saved attempt',
      saved: true,
    },
  ],
};
const fillNote = (text = 'Retained plain-text draft') =>
  fireEvent.change(screen.getByLabelText('Review text'), { target: { value: text } });
const send = () => fireEvent.submit(screen.getByRole('form', { name: 'Feedback review' }));

describe('Phase 10 receipt, retry and access lifecycle (test-only identities)', () => {
  it.each(['denied', 'deleted'] as const)('clears protected content on %s result', async (kind) => {
    render(<ReviewPanel state={{ kind: 'ready', view }} submit={async () => ({ ok: false, kind })} />);
    fillNote();
    send();
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('Session review: ' + kind));
    expect(screen.queryByText(view.statements[0].text)).not.toBeInTheDocument();
    expect(screen.queryByRole('form')).not.toBeInTheDocument();
  });
  it('requires matching committed receipt, preserves draft on invalid confirmation and refreshes after commit', async () => {
    let outcome: ReviewOutcome = { ok: true } as ReviewOutcome;
    const submit = vi.fn(async () => outcome),
      refresh = vi.fn();
    render(<ReviewPanel state={{ kind: 'ready', view }} submit={submit} refresh={refresh} />);
    fillNote();
    send();
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('invalid commit confirmation'));
    expect(screen.getByLabelText('Review text')).toHaveValue('Retained plain-text draft');
    expect(refresh).not.toHaveBeenCalled();
    outcome = receipt({ ...view, sessionId: 'foreign' });
    send();
    await waitFor(() => expect(submit).toHaveBeenCalledTimes(2));
    expect(screen.queryByText('Review saved.')).not.toBeInTheDocument();
    outcome = receipt();
    send();
    await waitFor(() => expect(screen.getByText('Review saved.')).toBeInTheDocument());
    expect(refresh).toHaveBeenCalledTimes(1);
    expect(screen.getByLabelText('Review text')).toHaveValue('');
    expect(screen.getByRole('button', { name: 'Save review' })).toBeDisabled();
  });
  it('blocks stale resubmit, refreshes revision without clearing draft and generates new retry token', async () => {
    const drafts: ReviewDraft[] = [];
    const submit = vi.fn(async (draft: ReviewDraft): Promise<ReviewOutcome> => {
      drafts.push(draft);
      return { ok: false, kind: 'conflict' };
    });
    const refresh = vi.fn();
    const display = render(<ReviewPanel state={{ kind: 'ready', view }} submit={submit} refresh={refresh} />);
    fillNote();
    send();
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('conflict'));
    send();
    expect(submit).toHaveBeenCalledTimes(1);
    await userEvent.click(screen.getByRole('button', { name: 'Refresh session' }));
    expect(refresh).toHaveBeenCalledTimes(2);
    display.rerender(
      <ReviewPanel
        state={{ kind: 'ready', view: { ...view, revision: 1 } }}
        submit={submit}
        refresh={refresh}
      />,
    );
    expect(screen.getByLabelText('Review text')).toHaveValue('Retained plain-text draft');
    expect(screen.getByRole('button', { name: 'Save review' })).toBeDisabled();
    await userEvent.click(screen.getByRole('button', { name: 'I have reviewed the updated history' }));
    expect(screen.getByRole('button', { name: 'Save review' })).toBeEnabled();
    send();
    await waitFor(() => expect(submit).toHaveBeenCalledTimes(2));
    expect(drafts[1].expectedRevision).toBe(1);
    expect(drafts[1].referenceRevision).toBe(2);
    expect(drafts[1].idempotencyKey).not.toBe(drafts[0].idempotencyKey);
  });
  it('aborts on source/reference change and ignores late success without clearing the new draft', async () => {
    let resolve: (outcome: ReviewOutcome) => void = () => {};
    let signal: AbortSignal | undefined;
    const submit = vi.fn((_draft: ReviewDraft, nextSignal: AbortSignal) => {
      signal = nextSignal;
      return new Promise<ReviewOutcome>((finish) => {
        resolve = finish;
      });
    });
    const display = render(<ReviewPanel state={{ kind: 'ready', view }} submit={submit} />);
    fillNote('Old draft');
    send();
    const newer = { ...view, referenceRevision: 3 };
    display.rerender(<ReviewPanel state={{ kind: 'ready', view: newer }} submit={submit} />);
    expect(signal?.aborted).toBe(true);
    expect(screen.getByLabelText('Review text')).toHaveValue('');
    fillNote('New draft');
    await act(async () => resolve(receipt()));
    expect(screen.getByLabelText('Review text')).toHaveValue('New draft');
    expect(screen.queryByText('Review saved.')).not.toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Saved session review' })).toHaveFocus();
  });
  it('ignores pending result when review revision refreshes, keeping input and enabling a new request', async () => {
    let resolve: (outcome: ReviewOutcome) => void = () => {};
    const signals: AbortSignal[] = [];
    const submit = (_draft: ReviewDraft, signal: AbortSignal) => {
      signals.push(signal);
      return new Promise<ReviewOutcome>((finish) => {
        resolve = finish;
      });
    };
    const display = render(<ReviewPanel state={{ kind: 'ready', view }} submit={submit} />);
    fillNote();
    send();
    display.rerender(
      <ReviewPanel state={{ kind: 'ready', view: { ...view, revision: 1 } }} submit={submit} />,
    );
    expect(signals[0].aborted).toBe(true);
    await act(async () => resolve(receipt()));
    expect(screen.getByLabelText('Review text')).toHaveValue('Retained plain-text draft');
    expect(screen.getByRole('button', { name: 'Save review' })).toBeEnabled();
  });
  it('retains draft on thrown network failure and shows manual refresh errors', async () => {
    const refresh = vi.fn(async () => {
      throw new Error('do not display raw server body');
    });
    render(
      <ReviewPanel
        state={{ kind: 'ready', view }}
        submit={async () => {
          throw new Error('private');
        }}
        refresh={refresh}
      />,
    );
    fillNote();
    send();
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('network'));
    await userEvent.click(screen.getByRole('button', { name: 'Refresh session' }));
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('refresh failed'));
    expect(screen.getByLabelText('Review text')).toHaveValue('Retained plain-text draft');
    expect(screen.queryByText(/raw server body/)).not.toBeInTheDocument();
  });
  it.each(['CORRECT', 'DISMISS'] as const)(
    'requires explicit confirmation and reason for %s',
    async (action) => {
      const submit = vi.fn(async (_draft: ReviewDraft): Promise<ReviewOutcome> => ({
        ok: false,
        kind: 'validation',
      }));
      render(<ReviewPanel state={{ kind: 'ready', view }} submit={submit} />);
      fireEvent.change(screen.getByLabelText('Action'), { target: { value: action } });
      fireEvent.change(screen.getByLabelText('Statement'), { target: { value: 'statement-10' } });
      if (action === 'CORRECT') fillNote('Correction');
      fireEvent.change(screen.getByLabelText('Explanation'), { target: { value: 'Test observation' } });
      send();
      expect(submit).not.toHaveBeenCalled();
      await userEvent.click(screen.getByRole('checkbox'));
      send();
      await waitFor(() => expect(submit).toHaveBeenCalledTimes(1));
      expect(submit.mock.calls[0][0]).toMatchObject({ action, statementId: 'statement-10' });
      expect(screen.getByText(/Dismiss does not delete the session/)).toBeInTheDocument();
    },
  );
  it('shows separate original, sources, human status and immutable superseded history in server order', () => {
    render(
      <ReviewPanel
        state={{
          kind: 'ready',
          view: {
            ...view,
            canWrite: false,
            revision: 2,
            history: [
              {
                id: 'event-2',
                action: 'DISMISS',
                statementId: 'statement-10',
                sequence: 2,
                text: '',
                reason: 'Current reason',
                reviewer: 'Synthetic pseudonym',
                time: '2026-12-12T00:00:00Z',
                superseded: false,
              },
              {
                id: 'event-1',
                action: 'CORRECT',
                statementId: 'statement-10',
                sequence: 1,
                text: '<img onerror=alert(1)>',
                reason: 'Earlier reason',
                reviewer: 'Synthetic pseudonym',
                time: '2026-12-12T01:00:00Z',
                superseded: true,
              },
            ],
          },
        }}
      />,
    );
    expect(screen.getByText(view.statements[0].text)).toBeInTheDocument();
    expect(screen.getByText(/Human review status: Dismissed/)).toBeInTheDocument();
    expect(screen.getByText(/test-feature.*Source unavailable/)).toBeInTheDocument();
    expect(screen.getByText('<img onerror=alert(1)>')).toBeInTheDocument();
    expect(document.querySelector('img')).toBeNull();
    expect(screen.getAllByRole('heading', { level: 3 }).map((node) => node.textContent)).toEqual([
      'MEASURED',
      'Human note — CORRECT',
      'Human note — DISMISS',
    ]);
    expect(screen.queryByRole('form')).not.toBeInTheDocument();
  });
});

describe('Phase 10 controlled queue and public MotionMirror reuse', () => {
  it('keeps URL-selected review tabs and injected P4 queue data after integrating main', async () => {
    render(
      <MemoryRouter initialEntries={['/supervisor?tab=reviews']}>
        <SupervisorWorkspace review={{ queue }} />
      </MemoryRouter>,
    );
    expect(screen.getByRole('tab', { name: 'Session review' })).toHaveAttribute('aria-selected', 'true');
    expect(screen.getByText('Synthetic saved attempt')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('tab', { name: 'Reference approval' }));
    expect(screen.getByRole('tab', { name: 'Reference approval' })).toHaveAttribute('aria-selected', 'true');
    await userEvent.click(screen.getByRole('tab', { name: 'Session review' }));
    expect(screen.getByText('Synthetic saved attempt')).toBeInTheDocument();
  });
  it('keeps actual supervisor gate unavailable and does not put drafts in browser storage', () => {
    const writes = vi.spyOn(Storage.prototype, 'setItem');
    const display = render(
      <MemoryRouter>
        <AuthProvider initialUser={null}>
          <SupervisorWorkspacePage />
        </AuthProvider>
      </MemoryRouter>,
    );
    expect(screen.getByText('Supervisor sign-in required')).toBeInTheDocument();
    expect(screen.queryByRole('form')).not.toBeInTheDocument();
    display.rerender(
      <ReviewPanel state={{ kind: 'ready', view }} submit={async () => ({ ok: false, kind: 'network' })} />,
    );
    fillNote('Synthetic ephemeral text');
    expect(writes).not.toHaveBeenCalled();
    writes.mockRestore();
  });
  it('does not render another source replay or accept oversized text', async () => {
    const submit = vi.fn(async (): Promise<ReviewOutcome> => ({ ok: false, kind: 'network' }));
    render(
      <ReviewQueuePanel
        queue={queue}
        selectedSessionId={view.sessionId}
        submit={submit}
        detail={{
          sessionId: view.sessionId,
          state: { kind: 'ready', view },
          replay: {
            sourceKey: 'other-source',
            status: 'ready',
            gate: 'ASSESSABLE',
            input: syntheticComparison(),
            alignment: computedAlignment,
            evidence: [],
          },
        }}
      />,
    );
    fillNote('x'.repeat(2001));
    send();
    expect(submit).not.toHaveBeenCalled();
    await userEvent.click(screen.getByRole('tab', { name: 'MotionMirror' }));
    expect(screen.getByText('Loading selected session…')).toBeInTheDocument();
    expect(screen.queryByRole('slider')).not.toBeInTheDocument();
  });
  it.each(['loading', 'denied', 'error'] as const)('does not retain old detail for queue %s', (kind) => {
    render(
      <ReviewQueuePanel
        queue={{ kind }}
        selectedSessionId={view.sessionId}
        detail={{ sessionId: view.sessionId, state: { kind: 'ready', view } }}
      />,
    );
    expect(screen.queryByText(view.statements[0].text)).not.toBeInTheDocument();
    expect(screen.getByText('Session queue: ' + kind + '.')).toBeInTheDocument();
  });
  it('shows empty/default queue and explicit stale/invalid selection states', async () => {
    const display = render(<ReviewQueuePanel />);
    expect(screen.getByText('No saved sessions available')).toBeInTheDocument();
    const select = vi.fn();
    display.rerender(
      <ReviewQueuePanel
        queue={queue}
        selectedSessionId={view.sessionId}
        detail={{ sessionId: 'old', state: { kind: 'ready', view } }}
        select={select}
      />,
    );
    await userEvent.click(screen.getByRole('button', { name: 'Synthetic saved attempt' }));
    expect(select).toHaveBeenCalledWith(view.sessionId);
    expect(screen.getByText('Loading selected session review…')).toBeInTheDocument();
    display.rerender(
      <ReviewQueuePanel
        queue={queue}
        selectedSessionId={view.sessionId}
        detail={{
          sessionId: view.sessionId,
          state: { kind: 'ready', view: { ...view, referenceRevision: 9 } },
        }}
      />,
    );
    expect(screen.getByRole('alert')).toHaveTextContent('mismatched analysis');
  });
  it('uses replay public entry, checks source key, and clears both panels after denied submit', async () => {
    const replay = {
      sourceKey: reviewIdentity(view),
      status: 'ready' as const,
      gate: 'ASSESSABLE' as const,
      input: syntheticComparison(),
      alignment: computedAlignment,
      evidence: [],
    };
    render(
      <ReviewQueuePanel
        queue={queue}
        selectedSessionId={view.sessionId}
        detail={{ sessionId: view.sessionId, state: { kind: 'ready', view }, replay }}
        submit={async () => ({ ok: false, kind: 'denied' })}
      />,
    );
    const reviewTab = screen.getByRole('tab', { name: 'Feedback and review' });
    fillNote('Keep draft while checking replay');
    reviewTab.focus();
    await userEvent.keyboard('{ArrowRight}');
    expect(screen.getByRole('slider', { name: 'Playback position' })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('tab', { name: 'Feedback and review' }));
    expect(screen.getByLabelText('Review text')).toHaveValue('Keep draft while checking replay');
    fillNote();
    send();
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('content cleared'));
    expect(screen.queryByRole('tab', { name: 'MotionMirror' })).not.toBeInTheDocument();
  });
  it('shows denied/deleted detail, rejects malformed payload and allows readonly refresh without writes', async () => {
    const display = render(<ReviewPanel state={{ kind: 'ready', view: null as unknown as ReviewView }} />);
    expect(screen.getByRole('alert')).toHaveTextContent('invalid payload');
    display.rerender(
      <ReviewQueuePanel
        queue={queue}
        selectedSessionId={view.sessionId}
        detail={{ sessionId: view.sessionId, state: { kind: 'deleted' } }}
      />,
    );
    expect(screen.getByText('Session review: deleted.')).toBeInTheDocument();
    const refresh = vi.fn(async () => {
      throw new Error('hidden');
    });
    display.rerender(
      <ReviewPanel state={{ kind: 'ready', view: { ...view, canWrite: false } }} refresh={refresh} />,
    );
    expect(screen.queryByRole('form')).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Refresh session' }));
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('refresh failed'));
  });
});
