/**
 * TEST-ONLY benchmark fixtures. Every value here is fabricated for automated
 * tests: dataset versions say TEST-FIXTURE and nothing here is a real result.
 * Never import this file from `src/`.
 */
import { configure } from '@testing-library/react';
import { vi } from 'vitest';
import type { BenchmarkRun } from '../src/shared/types/contracts';

// The Research Lab route is lazy-loaded, so its first render can exceed Testing Library's 1 s
// default on a cold or busy runner. Only files importing these fixtures are affected (Vitest
// isolates test files); assertions are unchanged.
configure({ asyncUtilTimeout: 5000 });

export const TEST_VERSION = 'TEST-FIXTURE-NOT-REAL';

export function fixtureRun(overrides: Partial<BenchmarkRun> = {}): BenchmarkRun {
  const model = overrides.model ?? 'logreg';
  const runId = overrides.run_id ?? `uiprmd_fixture/${model}`;
  return {
    run_id: runId,
    task_id: 'UIPRMD_M07_BINARY',
    dataset: 'UIPRMD',
    dataset_version: TEST_VERSION,
    split_id: 'uiprmd_m07_subject5fold_v1',
    model,
    commit: '0123456789abcdef0123456789abcdef01234567',
    seed: 0,
    metrics: { macro_f1: 0.5, macro_f1_ci_lower: 0.4, macro_f1_ci_upper: 0.6 },
    coverage: '40 recordings from 10 subjects, 5 subject-grouped out-of-fold test folds',
    status: 'COMPLETED',
    artifact_ref: `docs/experiments/${runId.replace('/', '__')}/`,
    limitations: ['TEST FIXTURE ONLY: fabricated values for automated tests.'],
    ...overrides,
  };
}

export function kimoreRun(model: string, mae: number, overrides: Partial<BenchmarkRun> = {}): BenchmarkRun {
  return fixtureRun({
    run_id: `kimore_fixture/${model}`,
    task_id: 'KIMORE_CTS_REGRESSION',
    dataset: 'KIMORE',
    split_id: 'kimore_ex1_subject5fold_v1',
    model,
    metrics: { mae, mae_ci_lower: mae - 0.5, mae_ci_upper: mae + 0.5 },
    artifact_ref: `docs/experiments/kimore_fixture__${model}/`,
    ...overrides,
  });
}

export function uiprmdRun(model: string, f1: number, overrides: Partial<BenchmarkRun> = {}): BenchmarkRun {
  return fixtureRun({
    model,
    run_id: `uiprmd_fixture/${model}`,
    metrics: {
      macro_f1: f1,
      macro_f1_ci_lower: Math.max(0, f1 - 0.1),
      macro_f1_ci_upper: Math.min(1, f1 + 0.1),
      recall_correct: 0.7,
      recall_suboptimal: 0.4,
    },
    ...overrides,
  });
}

export function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json', 'X-Request-ID': 'test-request' },
  });
}

/** Routes fetch by URL: the run list, run details, and anything else (exercise list → empty). */
export function mockBenchmarkApi(
  list: () => Response | Promise<Response>,
  detail?: (runId: string) => Response | Promise<Response>,
) {
  const fetchMock = vi.fn((input: RequestInfo | URL) => {
    const url = typeof input === 'string' ? input : input.toString();
    if (url.endsWith('/benchmark/runs')) return Promise.resolve(list());
    const match = url.match(/\/benchmark\/runs\/(.+)$/);
    if (match && detail)
      return Promise.resolve(detail(match[1].split('/').map(decodeURIComponent).join('/')));
    return Promise.resolve(json({ data: [], request_id: 'test-request' }));
  });
  vi.stubGlobal('fetch', fetchMock);
  return fetchMock;
}

export const envelope = (data: unknown) => json({ data, request_id: 'test-request' });
