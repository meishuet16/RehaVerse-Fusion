import { ApiError, apiGet } from '../../../shared/services/apiClient';
import type { BenchmarkRun } from '../../../shared/types/contracts';
import { InvalidBenchmarkResponse, parseRun, parseRuns, type ParsedRuns } from '../model/validation';

/** Code used when a response arrives but fails the Research Lab's checks. */
export const INVALID_RESPONSE = 'INVALID_RESPONSE';

function invalid(): ApiError {
  return new ApiError(200, INVALID_RESPONSE, 'The published results could not be checked.', null);
}

/** Run ids may contain "/" (`<run>/<model>`): encode each segment, keep the separators. */
export function benchmarkRunPath(runId: string): string {
  return `/benchmark/runs/${runId.split('/').map(encodeURIComponent).join('/')}`;
}

async function guarded<T>(request: () => Promise<unknown>, parse: (payload: unknown) => T): Promise<T> {
  let payload: unknown;
  try {
    payload = await request();
  } catch (error) {
    if (error instanceof ApiError || (error instanceof DOMException && error.name === 'AbortError'))
      throw error;
    // e.g. a success status without a JSON envelope
    throw invalid();
  }
  try {
    return parse(payload);
  } catch (error) {
    if (error instanceof InvalidBenchmarkResponse) throw invalid();
    throw error;
  }
}

/** All verified, published benchmark runs, validated at the boundary. */
export function fetchBenchmarkRuns(signal?: AbortSignal): Promise<ParsedRuns> {
  return guarded(
    () => apiGet<unknown>('/benchmark/runs', { signal }),
    (payload) => parseRuns(payload),
  );
}

/** One published run, re-read from its detail route. */
export function fetchBenchmarkRun(runId: string, signal?: AbortSignal): Promise<BenchmarkRun> {
  return guarded(
    () => apiGet<unknown>(benchmarkRunPath(runId), { signal }),
    (payload) => {
      const run = parseRun(payload);
      if (!run || run.run_id !== runId) throw new InvalidBenchmarkResponse();
      return run;
    },
  );
}
