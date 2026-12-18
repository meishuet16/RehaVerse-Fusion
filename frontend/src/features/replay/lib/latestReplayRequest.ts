import { ApiError } from '../../../shared/services/apiClient';

/** Injected-provider request lifecycle only; no unapproved URL, auth or payload schema. */
export type LoadFailure =
  | 'unauthenticated'
  | 'denied'
  | 'not_found'
  | 'deleted'
  | 'conflict'
  | 'network'
  | 'malformed'
  | 'invalid_input'
  | 'service_unavailable'
  | 'analysis_unavailable';
export class ReplayLoadFailure extends Error {
  readonly kind: LoadFailure;
  constructor(kind: LoadFailure) {
    super(kind);
    this.kind = kind;
  }
}
export type LoadState<T> = {
  status: 'empty' | 'loading' | 'ready' | 'error';
  data: T | null;
  failure?: LoadFailure;
};

export class LatestReplayRequest<T> {
  private generation = 0;
  private pending: AbortController | null = null;
  private selected: string | null = null;
  private listeners = new Set<() => void>();
  state: LoadState<T> = { status: 'empty', data: null };
  constructor(
    privateProvider: (id: string, signal: AbortSignal) => Promise<unknown>,
    privateValidator: (value: unknown, selectedId: string) => value is T,
  ) {
    this.provider = privateProvider;
    this.validate = privateValidator;
  }
  private provider: (id: string, signal: AbortSignal) => Promise<unknown>;
  private validate: (value: unknown, selectedId: string) => value is T;
  get currentId() {
    return this.selected;
  }
  getSnapshot = () => this.state;
  subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  };
  private update(state: LoadState<T>) {
    this.state = state;
    this.listeners.forEach((listener) => listener());
  }
  clear() {
    this.generation++;
    this.pending?.abort();
    this.pending = null;
    this.selected = null;
    this.update({ status: 'empty', data: null });
  }
  async select(id: string) {
    this.clear();
    if (!id.trim()) return;
    const generation = this.generation;
    this.selected = id;
    const pending = new AbortController();
    this.pending = pending;
    this.update({ status: 'loading', data: null });
    try {
      const value = await this.provider(id, pending.signal);
      if (generation !== this.generation || pending.signal.aborted) return;
      let valid = false;
      try {
        valid = this.validate(value, id);
      } catch {
        /* Decoder failure is malformed, not network. */
      }
      this.update(
        valid ? { status: 'ready', data: value as T } : { status: 'error', data: null, failure: 'malformed' },
      );
    } catch (error) {
      if (generation !== this.generation || pending.signal.aborted) return;
      const failure: LoadFailure =
        error instanceof ReplayLoadFailure
          ? error.kind
          : error instanceof ApiError
            ? error.code === 'INVALID_RESPONSE'
              ? 'malformed'
              : ((
                  {
                    401: 'unauthenticated',
                    403: 'denied',
                    404: 'not_found',
                    409: 'conflict',
                    422: 'invalid_input',
                    503: 'service_unavailable',
                  } as const
                )[error.status as 401 | 403 | 404 | 409 | 422 | 503] ?? 'network')
            : 'network';
      this.update({
        status: 'error',
        data: null,
        failure,
      });
    } finally {
      if (generation === this.generation) this.pending = null;
    }
  }
}
