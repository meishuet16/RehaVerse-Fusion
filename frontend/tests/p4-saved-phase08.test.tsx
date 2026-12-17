import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { apiGet, ApiError } from '../src/shared/services/apiClient';
import { SavedReplayConsumer } from '../src/features/replay/components/SavedReplayConsumer';
import { LatestReplayRequest } from '../src/features/replay/lib/latestReplayRequest';
import { savedReplayKey, validSavedSnapshot } from '../src/features/replay/lib/savedReplaySnapshot';
import type {
  SavedReplaySelection,
  SavedReplaySnapshot,
} from '../src/features/replay/lib/savedReplaySnapshot';
import { syntheticComparison, computedAlignment } from './poc/syntheticSketch';

const selection: SavedReplaySelection = {
  sessionId: 'synthetic-saved',
  analysisId: 'synthetic-analysis',
  referenceId: 'synthetic-reference',
  referenceRevision: 2,
};
function snapshot(target = selection): SavedReplaySnapshot {
  const key = savedReplayKey(target);
  const versions = {
    pipeline: 'synthetic-angle-producer-v1',
    feature: 'synthetic-angle-v1',
    coordinates: 'synthetic-display-0-100-v1',
  };
  return {
    ...target,
    formatVersion: 'p4-private-saved-view-v1',
    referenceVersions: { ...versions },
    attemptVersions: { ...versions },
    view: {
      sourceKey: key,
      status: 'ready',
      gate: 'ASSESSABLE',
      // Test-only simulation of an approved saved response using synthetic coordinates.
      input: { ...syntheticComparison(), sourceKey: key, provenance: 'APPROVED_INPUT' },
      alignment: computedAlignment,
      evidence: [],
    },
  };
}

describe('Phase 08 private decoded-view contract, not server DTO approval', () => {
  it('validates executed fixture path/clocks/pause while preserving arrays', () => {
    const value = snapshot(),
      before = JSON.stringify(value);
    expect(validSavedSnapshot(value, selection)).toBe(true);
    expect(JSON.stringify(value)).toBe(before);
  });
  it.each(['sessionId', 'analysisId', 'referenceId', 'referenceRevision', 'formatVersion'] as const)(
    'rejects mismatched %s',
    (field) => {
      expect(
        validSavedSnapshot(
          { ...snapshot(), [field]: field === 'referenceRevision' ? 1 : 'wrong' },
          selection,
        ),
      ).toBe(false);
    },
  );
  it('rejects unknown fields, malformed/empty views and incompatible producer metadata', () => {
    for (const value of [
      null,
      {},
      { ...snapshot(), rawVideo: 'must never be used' },
      { ...snapshot(), view: null },
      { ...snapshot(), attemptVersions: { pipeline: 'other', feature: 'other', coordinates: 'other' } },
    ]) {
      expect(validSavedSnapshot(value, selection)).toBe(false);
    }
    const value = snapshot();
    if (value.view.status !== 'ready') throw new Error('test fixture');
    expect(
      validSavedSnapshot(
        { ...value, view: { ...value.view, input: { ...value.view.input, attempt: [] } } },
        selection,
      ),
    ).toBe(false);
    expect(
      validSavedSnapshot({ ...value, view: { ...value.view, sourceKey: 'foreign-source' } }, selection),
    ).toBe(false);
    expect(
      validSavedSnapshot(
        {
          ...value,
          view: {
            ...value.view,
            input: { ...value.view.input, pause: { durationMs: NaN, version: 'invalid' } },
          },
        },
        selection,
      ),
    ).toBe(false);
  });
  it('accepts explicit incomplete/rejected state without inventing an alignment or pause', () => {
    const value = snapshot();
    if (value.view.status !== 'ready') throw new Error('test fixture');
    const incomplete = {
      ...value,
      view: {
        ...value.view,
        status: 'incomplete',
        reason: 'Alignment unavailable',
        alignment: null,
        input: {
          ...value.view.input,
          pause: { durationMs: null, reason: 'Unobserved interval', version: 'supplied' },
        },
      },
    };
    expect(validSavedSnapshot(incomplete, selection)).toBe(true);
    expect(
      validSavedSnapshot(
        {
          ...value,
          referenceVersions: {},
          attemptVersions: {},
          view: { sourceKey: savedReplayKey(selection), status: 'rejected', reason: 'Reference unavailable' },
        },
        selection,
      ),
    ).toBe(true);
    expect(validSavedSnapshot({ ...value, view: { ...value.view, gate: 'UNASSESSABLE' } }, selection)).toBe(
      false,
    );
  });
});

describe('Phase 08 saved consumer cancellation and shared-client failures', () => {
  it('never fetches with no/invalid selection and shows no fabricated session', () => {
    const provider = vi.fn(async () => snapshot());
    const display = render(<SavedReplayConsumer selection={null} provider={provider} />);
    expect(screen.getByText('No session selected.')).toBeInTheDocument();
    expect(provider).not.toHaveBeenCalled();
    display.rerender(
      <SavedReplayConsumer selection={{ ...selection, referenceRevision: 0 }} provider={provider} />,
    );
    expect(screen.getByRole('alert')).toHaveTextContent('invalid selected session');
    expect(provider).not.toHaveBeenCalled();
  });
  it('loads both modes through existing envelope client with abort, retains original reference version', async () => {
    const fetcher = vi.fn(
      async (_url: unknown, _init: RequestInit) =>
        new Response(JSON.stringify({ data: snapshot(), request_id: 'synthetic-test' }), {
          headers: { 'Content-Type': 'application/json' },
        }),
    );
    vi.stubGlobal('fetch', fetcher);
    // Deliberately test-only URL. No production replay endpoint is selected here.
    const provider = (id: string, signal: AbortSignal) =>
      apiGet<unknown>('/_p4-test-only/' + encodeURIComponent(id), { signal });
    const display = render(<SavedReplayConsumer selection={selection} provider={provider} />);
    await screen.findByRole('slider', { name: 'Playback position' });
    expect(fetcher).toHaveBeenCalledWith(
      '/api/v1/_p4-test-only/synthetic-saved',
      expect.objectContaining({ method: 'GET', signal: expect.any(AbortSignal) }),
    );
    fireEvent.click(screen.getByRole('tab', { name: 'DTW-aligned phase' }));
    fireEvent.change(screen.getByRole('slider'), { target: { value: '10500' } });
    expect(screen.getByText('Original time: 2.000 s')).toBeInTheDocument();
    expect(screen.getByText('Original time: 3.500 s')).toBeInTheDocument();
    expect(screen.getByText(/Original-time pause: 1.500 s/)).toBeInTheDocument();
    display.unmount();
    const signal = fetcher.mock.calls[0][1].signal as AbortSignal;
    expect(signal).toBeInstanceOf(AbortSignal); // completed fetch is not pending work
  });
  it.each([
    [401, /Sign-in required/],
    [403, /Permission denied/],
    [404, /missing or inaccessible/],
    [409, /revision changed/],
    [500, /could not be loaded/],
  ] as const)('withholds old content for HTTP %s', async (status, message) => {
    const fetcher = vi.fn(
      async () =>
        new Response(
          JSON.stringify({
            error: { code: 'TEST_FAILURE', message: 'private raw body must not display' },
            request_id: 'test',
          }),
          { status, headers: { 'Content-Type': 'application/json' } },
        ),
    );
    vi.stubGlobal('fetch', fetcher);
    const provider = (_id: string, signal: AbortSignal) => apiGet<unknown>('/_p4-test-only', { signal });
    render(<SavedReplayConsumer selection={selection} provider={provider} />);
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent(message));
    expect(screen.queryByRole('slider')).not.toBeInTheDocument();
    expect(screen.queryByText(/private raw body/)).not.toBeInTheDocument();
  });
  it('clears loaded data before retry failure, never falls back to a synthetic replay', async () => {
    let fail = false;
    const provider = vi.fn(async () => {
      if (fail) throw new ApiError(403, 'FORBIDDEN', 'private', null);
      return snapshot();
    });
    const display = render(<SavedReplayConsumer selection={selection} provider={provider} />);
    await screen.findByRole('slider');
    fail = true;
    const next = { ...selection, sessionId: 'new-synthetic-selection' };
    display.rerender(<SavedReplayConsumer selection={next} provider={provider} />);
    expect(screen.queryByRole('slider')).not.toBeInTheDocument();
    await screen.findByRole('alert');
    fireEvent.click(screen.getByRole('button', { name: 'Retry replay' }));
    expect(screen.getByText('Loading saved replay…')).toBeInTheDocument();
    await screen.findByRole('alert');
    expect(screen.queryByRole('slider')).not.toBeInTheDocument();
    expect(provider).toHaveBeenCalledTimes(3);
  });
  it('aborts old selection/unmount and ignores late providers that disregard abort', async () => {
    const pending: { resolve: (value: unknown) => void; signal: AbortSignal }[] = [];
    const provider = (_id: string, signal: AbortSignal) =>
      new Promise<unknown>((resolve) => pending.push({ resolve, signal }));
    const display = render(<SavedReplayConsumer selection={selection} provider={provider} />);
    const newer = { ...selection, sessionId: 'newer' };
    display.rerender(<SavedReplayConsumer selection={newer} provider={provider} />);
    expect(pending[0].signal.aborted).toBe(true);
    await act(async () => pending[0].resolve(snapshot()));
    expect(screen.queryByRole('slider')).not.toBeInTheDocument();
    await act(async () => pending[1].resolve(snapshot(newer)));
    expect(screen.getByRole('slider')).toBeInTheDocument();
    display.rerender(
      <SavedReplayConsumer selection={{ ...newer, sessionId: 'pending-at-unmount' }} provider={provider} />,
    );
    display.unmount();
    expect(pending[2].signal.aborted).toBe(true);
  });
  it('withholds malformed envelope and decoder exceptions as malformed, not network', async () => {
    const provider = vi.fn(async () => ({ data: snapshot() })); // provider must decode the envelope first
    render(<SavedReplayConsumer selection={selection} provider={provider} />);
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('invalid saved payload'));
    const request = new LatestReplayRequest<string>(
      async () => 'test',
      (_v): _v is string => {
        throw new Error('invalid decoder');
      },
    );
    await request.select('synthetic');
    expect(request.state).toEqual({ status: 'error', data: null, failure: 'malformed' });
  });
  it('notifies subscriptions and clears ephemeral data rather than keeping a cache', async () => {
    const request = new LatestReplayRequest(
      async () => 'synthetic-result',
      (value): value is string => typeof value === 'string',
    );
    const listener = vi.fn(),
      unsubscribe = request.subscribe(listener);
    await request.select('test');
    expect(request.getSnapshot().data).toBe('synthetic-result');
    expect(listener).toHaveBeenCalled();
    request.clear();
    expect(request.getSnapshot().data).toBeNull();
    unsubscribe();
    listener.mockClear();
    request.clear();
    expect(listener).not.toHaveBeenCalled();
  });
});
