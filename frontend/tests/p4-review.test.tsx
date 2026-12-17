import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { ReviewPanel } from '../src/features/review/ReviewPanel';
import type { ReviewDraft, ReviewView, ReviewOutcome } from '../src/features/review/ReviewPanel';

const view: ReviewView = {
  sessionId: 'synthetic-session',
  analysisId: 'synthetic-analysis',
  referenceRevision: 1,
  revision: 0,
  canWrite: true,
  statements: [
    {
      id: 's1',
      text: '<script>original</script>',
      source: 'FUZZY_RULE',
      version: 'v1',
      uncertainty: 'Synthetic test only',
    },
  ],
  history: [],
};

describe('isolated human review UI (no auth/API integration)', () => {
  it('renders original and history as escaped text and hides writes for read-only', () => {
    render(
      <ReviewPanel
        state={{
          kind: 'ready',
          view: {
            ...view,
            canWrite: false,
            history: [
              {
                id: 'h1',
                action: 'CORRECT',
                text: '<img onerror=alert(1)>',
                reason: 'Observed',
                reviewer: 'test supervisor',
                time: '2026-12-12T00:00:00Z',
                superseded: true,
              },
            ],
          },
        }}
      />,
    );
    expect(screen.getByText('<script>original</script>')).toBeInTheDocument();
    expect(screen.getByText('<img onerror=alert(1)>')).toBeInTheDocument();
    expect(document.querySelector('script')).toBeNull();
    expect(screen.queryByRole('button', { name: 'Save review' })).not.toBeInTheDocument();
  });
  it('retains draft and idempotency key on failure, prevents double submit and clears only after success', async () => {
    const drafts: ReviewDraft[] = [];
    let finish: (value: ReviewOutcome) => void = () => {};
    const submit = vi.fn((draft: ReviewDraft) => {
      drafts.push(draft);
      return new Promise<ReviewOutcome>((resolve) => {
        finish = resolve;
      });
    });
    render(<ReviewPanel state={{ kind: 'ready', view }} submit={submit} />);
    fireEvent.change(screen.getByLabelText('Review text'), { target: { value: 'Human note draft' } });
    fireEvent.submit(screen.getByRole('form', { name: 'Feedback review' }));
    fireEvent.submit(screen.getByRole('form', { name: 'Feedback review' }));
    expect(submit).toHaveBeenCalledTimes(1);
    expect(screen.getByRole('button', { name: 'Saving…' })).toBeDisabled();
    await act(async () => finish({ ok: false, kind: 'network' }));
    expect(screen.getByLabelText('Review text')).toHaveValue('Human note draft');
    fireEvent.submit(screen.getByRole('form', { name: 'Feedback review' }));
    expect(drafts[1].idempotencyKey).toBe(drafts[0].idempotencyKey);
    await act(async () =>
      finish({
        ok: true,
        committed: {
          eventId: 'synthetic-event',
          sessionId: view.sessionId,
          analysisId: view.analysisId,
          referenceRevision: 1,
          revision: 1,
        },
      }),
    );
    expect(screen.getByLabelText('Review text')).toHaveValue('');
    expect(screen.getByText('Review saved.')).toBeInTheDocument();
  });
  it('validates corrections, retains conflict draft and resets on session change/deletion', async () => {
    const submit = vi.fn(async () => ({ ok: false as const, kind: 'conflict' as const }));
    const display = render(<ReviewPanel state={{ kind: 'ready', view }} submit={submit} />);
    fireEvent.change(screen.getByLabelText('Action'), { target: { value: 'CORRECT' } });
    fireEvent.submit(screen.getByRole('form', { name: 'Feedback review' }));
    expect(submit).not.toHaveBeenCalled();
    fireEvent.change(screen.getByLabelText('Statement'), { target: { value: 's1' } });
    fireEvent.change(screen.getByLabelText('Review text'), { target: { value: 'Correction' } });
    fireEvent.change(screen.getByLabelText('Explanation'), { target: { value: 'Observed evidence' } });
    fireEvent.click(screen.getByRole('checkbox'));
    fireEvent.submit(screen.getByRole('form', { name: 'Feedback review' }));
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('conflict'));
    expect(screen.getByLabelText('Review text')).toHaveValue('Correction');
    display.rerender(
      <ReviewPanel state={{ kind: 'ready', view: { ...view, sessionId: 'different' } }} submit={submit} />,
    );
    expect(screen.getByLabelText('Review text')).toHaveValue('');
    display.rerender(<ReviewPanel state={{ kind: 'deleted' }} submit={submit} />);
    expect(screen.queryByText('<script>original</script>')).not.toBeInTheDocument();
    expect(screen.getByText('Session review: deleted.')).toBeInTheDocument();
  });
});
