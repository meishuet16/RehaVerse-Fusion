import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { benchmarkRunPath, fetchBenchmarkRuns } from '../src/features/benchmark/api/benchmarkApi';
import { parseRuns } from '../src/features/benchmark/model/validation';
import { envelope, fixtureRun, json, mockBenchmarkApi } from './benchmarkFixtures';
import { renderAt } from './utils';

describe('benchmark response validation', () => {
  it('rejects a non-list payload as invalid', () => {
    expect(() => parseRuns({ runs: [] })).toThrow();
  });

  it('excludes ineligible records and counts them', () => {
    const ok = fixtureRun();
    const { runs, excluded } = parseRuns([
      ok,
      fixtureRun({ run_id: 'a/x', status: 'FAILED' }),
      fixtureRun({ run_id: 'b/x', task_id: 'SYNTHETIC_DEV' }),
      fixtureRun({ run_id: 'c/x', metrics: { macro_f1: Number.NaN } }),
      fixtureRun({ run_id: 'd/x', artifact_ref: 'C:\\Users\\someone\\run' }),
      { ...fixtureRun({ run_id: 'e/x' }), seed: '0' },
    ]);
    expect(runs).toEqual([ok]);
    expect(excluded).toBe(5);
  });

  it('drops every copy of a repeated run id', () => {
    const run = fixtureRun();
    expect(parseRuns([run, run]).runs).toEqual([]);
  });

  it('encodes run ids per segment for the detail route', () => {
    expect(benchmarkRunPath('run a/cnn1d')).toBe('/benchmark/runs/run%20a/cnn1d');
  });

  it('treats a success without an envelope as invalid, not as a network failure', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('<html>', { status: 200 })));
    await expect(fetchBenchmarkRuns()).rejects.toMatchObject({ code: 'INVALID_RESPONSE' });
  });
});

describe('Research Lab data states', () => {
  it('shows loading, then an honest empty state', async () => {
    let resolve: (r: Response) => void = () => {};
    mockBenchmarkApi(() => new Promise<Response>((r) => (resolve = r)));
    renderAt('/research');
    expect(await screen.findByText(/loading published results/i)).toBeInTheDocument();
    resolve(envelope([]));
    expect((await screen.findAllByText(/no published results yet/i)).length).toBeGreaterThan(0);
  });

  it.each([
    [404, 'NOT_FOUND'],
    [503, 'BENCHMARK_EVIDENCE_UNAVAILABLE'],
  ])('treats %i as results not available (not empty)', async (status, code) => {
    mockBenchmarkApi(() => json({ error: { code, message: 'x' }, request_id: 'r' }, status));
    renderAt('/research');
    expect(await screen.findByText(/published results are not available here yet/i)).toBeInTheDocument();
    expect(screen.queryByText(/no published results yet/i)).not.toBeInTheDocument();
  });

  it('shows an invalid-response state', async () => {
    mockBenchmarkApi(() => envelope({ not: 'a list' }));
    renderAt('/research');
    expect(await screen.findByText(/results could not be shown/i)).toBeInTheDocument();
  });

  it('recovers from a network failure on retry', async () => {
    let fail = true;
    const fetchMock = vi.fn((input: RequestInfo | URL) => {
      const url = String(input);
      if (url.endsWith('/benchmark/runs') && fail) return Promise.reject(new TypeError('Failed to fetch'));
      return Promise.resolve(envelope([]));
    });
    vi.stubGlobal('fetch', fetchMock);
    renderAt('/research');
    expect(await screen.findByText(/can’t reach rehaverse/i)).toBeInTheDocument();
    fail = false;
    await userEvent.click(screen.getByRole('button', { name: /try again/i }));
    expect((await screen.findAllByText(/no published results yet/i)).length).toBeGreaterThan(0);
  });
});

it('bounds stalled requests without treating unmount as a timeout', async () => {
  vi.useFakeTimers();
  try {
    vi.stubGlobal(
      'fetch',
      (_url: string, init: RequestInit) =>
        new Promise<Response>((_resolve, reject) => {
          init.signal?.addEventListener('abort', () => reject(new DOMException('Cancelled', 'AbortError')));
        }),
    );
    const stalled = expect(fetchBenchmarkRuns()).rejects.toMatchObject({ code: 'BENCHMARK_TIMEOUT' });
    await vi.advanceTimersByTimeAsync(15000);
    await stalled;
    const caller = new AbortController();
    const cancelled = expect(fetchBenchmarkRuns(caller.signal)).rejects.toMatchObject({ name: 'AbortError' });
    caller.abort();
    await cancelled;
  } finally {
    vi.useRealTimers();
  }
});

it.each([
  [401, 'Sign in again'],
  [403, 'Evaluator access required'],
  [500, 'Something went wrong loading results'],
] as const)('keeps HTTP %i distinct from an empty publication registry', async (status, title) => {
  mockBenchmarkApi(() => json({ error: { code: 'ERROR', message: 'x' }, request_id: 'r' }, status));
  renderAt('/research');
  expect(await screen.findByText(title)).toBeInTheDocument();
  expect(screen.queryByText('No published results yet')).not.toBeInTheDocument();
  expect(screen.queryByText('Publication disabled')).not.toBeInTheDocument();
});

it('explains both study gates without inventing results', async () => {
  mockBenchmarkApi(() => envelope([]));
  renderAt('/research');
  expect(await screen.findByText('Regression blocked')).toBeVisible();
  await userEvent.click(screen.getByRole('tab', { name: /ui-prmd/i }));
  expect(screen.getByText('Publication disabled')).toBeVisible();
  expect(screen.queryByRole('figure')).not.toBeInTheDocument();
});

it('never mixes test and release records', () => {
  expect(() =>
    parseRuns([fixtureRun(), fixtureRun({ run_id: 'real/logreg', dataset_version: 'v1' })]),
  ).toThrow();
});
