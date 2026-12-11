/** Injected-provider request lifecycle only; no unapproved URL, auth or payload schema. */
export type LoadFailure = 'denied' | 'deleted' | 'conflict' | 'network' | 'malformed';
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
  state: LoadState<T> = { status: 'empty', data: null };
  constructor(
    privateProvider: (id: string, signal: AbortSignal) => Promise<unknown>,
    privateValidator: (value: unknown) => value is T,
  ) {
    this.provider = privateProvider;
    this.validate = privateValidator;
  }
  private provider: (id: string, signal: AbortSignal) => Promise<unknown>;
  private validate: (value: unknown) => value is T;
  clear() {
    this.generation++;
    this.pending?.abort();
    this.pending = null;
    this.state = { status: 'empty', data: null };
  }
  async select(id: string) {
    this.clear();
    if (!id.trim()) return;
    const generation = this.generation;
    const pending = new AbortController();
    this.pending = pending;
    this.state = { status: 'loading', data: null };
    try {
      const value = await this.provider(id, pending.signal);
      if (generation !== this.generation || pending.signal.aborted) return;
      this.state = this.validate(value)
        ? { status: 'ready', data: value }
        : { status: 'error', data: null, failure: 'malformed' };
    } catch (error) {
      if (generation !== this.generation || pending.signal.aborted) return;
      this.state = {
        status: 'error',
        data: null,
        failure: error instanceof ReplayLoadFailure ? error.kind : 'network',
      };
    } finally {
      if (generation === this.generation) this.pending = null;
    }
  }
}
