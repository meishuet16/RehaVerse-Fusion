import { render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ReplayWorkspace } from '../src/features/replay/components/ReplayWorkspace';
import { SavedReplayConsumer } from '../src/features/replay/components/SavedReplayConsumer';
import { classifySequenceProvenance } from '../src/features/replay/lib/analysisProvenance';
import { adaptSharedReplay } from '../src/features/replay/lib/sharedAnalysisAdapter';
import { validSavedSnapshot } from '../src/features/replay/lib/savedReplaySnapshot';
import { loadReviewSelection, submitReview } from '../src/features/review/lib/reviewApi';
import { fixture, projection } from './poc/sharedAnalysisFixture';

const sources = ['APPROVED_RECORDING', 'CAMERA', 'SYNTHETIC'] as const;
const json = (data: unknown) =>
  new Response(JSON.stringify({ data, request_id: null }), {
    headers: { 'Content-Type': 'application/json' },
  });
afterEach(() => vi.unstubAllGlobals());

describe('saved replay provenance', () => {
  it.each(sources.flatMap((reference) => sources.map((attempt) => [reference, attempt] as const)))(
    'requires both sources to be approved: %s / %s',
    async (reference, attempt) => {
      const response = fixture();
      const analysis = response.data;
      analysis.reference.source = reference;
      analysis.attempt.source = attempt;
      const before = JSON.stringify(response);
      const snapshot = adaptSharedReplay(response, analysis.binding, projection);
      expect(JSON.stringify(response)).toBe(before);
      const approved = reference === 'APPROVED_RECORDING' && attempt === 'APPROVED_RECORDING';
      expect(snapshot.view.status).toBe(approved ? 'ready' : 'unavailable');
      expect(validSavedSnapshot(snapshot, snapshot)).toBe(true);
      if (!approved) {
        expect(snapshot.view).toMatchObject({ reason: expect.stringContaining(reference + ' / ' + attempt) });
        render(<ReplayWorkspace selectedSourceKey={snapshot.view.sourceKey} state={snapshot.view} />);
        expect(screen.getByRole('alert')).toHaveTextContent('requires approved recordings');
        expect(screen.queryByRole('slider')).not.toBeInTheDocument();
      }
      const fetcher = vi.fn(async (url: string) => {
        if (url.endsWith('/replay')) return json(analysis);
        if (url.endsWith('/reviews'))
          return json({
            binding: analysis.binding,
            revision: 0,
            original_statements: analysis.statements,
            events: [],
          });
        return json({ binding: analysis.binding, status: 'SAVED', created_at: '2026-12-17T12:00:00Z' });
      });
      vi.stubGlobal('fetch', fetcher);
      const signal = new AbortController().signal;
      const draft = {
        action: 'NOTE' as const,
        statementId: null,
        text: 'Note',
        reason: '',
        analysisId: analysis.binding.analysis_id,
        referenceRevision: analysis.binding.reference_revision,
        expectedRevision: 0,
        idempotencyKey: 'test-key',
      };
      if (!approved) {
        await expect(loadReviewSelection(analysis.binding.session_id, signal, projection)).rejects.toThrow();
        expect(fetcher.mock.calls.some(([url]) => url.endsWith('/reviews'))).toBe(false);
        fetcher.mockClear();
        expect(await submitReview(analysis, draft, signal)).toEqual({ ok: false, kind: 'validation' });
        expect(fetcher).not.toHaveBeenCalled();
      } else {
        await expect(
          loadReviewSelection(analysis.binding.session_id, signal, projection),
        ).resolves.toBeDefined();
      }
    },
  );

  it.each([undefined, null, '', 'UNKNOWN', {}, 1])('rejects missing or invalid source %s', (source) => {
    expect(classifySequenceProvenance('APPROVED_RECORDING', source)).toBe('invalid');
    const response = fixture();
    const invalid = {
      ...response,
      data: { ...response.data, attempt: { ...response.data.attempt, source } },
    };
    expect(() => adaptSharedReplay(invalid, response.data.binding, projection)).toThrow();
  });

  it('rejects inconsistent source labels and synthetic saved playback', async () => {
    const response = fixture();
    const snapshot = adaptSharedReplay(response, response.data.binding, projection);
    if (snapshot.view.status !== 'ready' || !snapshot.view.summary) throw new Error('fixture');
    const view = snapshot.view;
    expect(
      validSavedSnapshot(
        {
          ...snapshot,
          view: { ...view, summary: { ...view.summary, attemptSource: 'CAMERA' } },
        },
        snapshot,
      ),
    ).toBe(false);
    const synthetic = {
      ...snapshot,
      view: {
        ...view,
        input: { ...view.input, provenance: 'SYNTHETIC' },
        summary: { ...view.summary, referenceSource: 'SYNTHETIC', attemptSource: 'SYNTHETIC' },
      },
    };
    render(<SavedReplayConsumer selection={snapshot} provider={async () => synthetic} />);
    expect(await screen.findByRole('alert')).toHaveTextContent('invalid saved payload');
    expect(screen.queryByRole('slider')).not.toBeInTheDocument();
  });
});
