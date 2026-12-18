import { useApiResource } from '../../../shared/hooks/useApiResource';
import type { ApiError } from '../../../shared/services/apiClient';
import type { BenchmarkRun } from '../../../shared/types/contracts';
import { fetchBenchmarkRuns, INVALID_RESPONSE } from './benchmarkApi';

export type LabDataState =
  | { kind: 'loading' }
  | { kind: 'ready'; runs: BenchmarkRun[]; excluded: number }
  /** Results are not connected or could not be read (e.g. route not registered, evidence unreadable). */
  | { kind: 'unavailable' }
  /** A response arrived but did not pass validation. */
  | { kind: 'invalid' }
  /** The service could not be reached. */
  | { kind: 'unauthorized' }
  | { kind: 'forbidden' }
  | { kind: 'network' }
  | { kind: 'error' };

export function classifyError(error: ApiError): LabDataState['kind'] {
  if (error.status === 401) return 'unauthorized';
  if (error.status === 403) return 'forbidden';
  if (error.code === INVALID_RESPONSE) return 'invalid';
  if (error.isNetworkError || error.status === 502 || error.status === 504) return 'network';
  if (error.status === 404 || error.status === 501 || error.status === 503) return 'unavailable';
  return 'error';
}

/** Loads published runs once; `retry` repeats the request after a user action. */
export function useBenchmarkData(): { data: LabDataState; retry: () => void } {
  const { state, reload } = useApiResource(fetchBenchmarkRuns);
  let data: LabDataState;
  if (state.status === 'loading') data = { kind: 'loading' };
  else if (state.status === 'success') data = { kind: 'ready', ...state.data };
  else data = { kind: classifyError(state.error) } as LabDataState;
  return { data, retry: reload };
}
