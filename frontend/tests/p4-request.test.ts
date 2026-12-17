import { describe, expect, it } from 'vitest';
import { LatestReplayRequest, ReplayLoadFailure } from '../src/features/replay/lib/latestReplayRequest';

describe('P4 injected replay request lifecycle (no live API)', () => {
  const valid = (v: unknown): v is string => typeof v === 'string';
  it('aborts old requests and ignores late results even if provider ignores abort', async () => {
    const resolves: ((v: unknown) => void)[] = [],
      signals: AbortSignal[] = [];
    const request = new LatestReplayRequest((_id, signal) => {
      signals.push(signal);
      return new Promise((resolve) => resolves.push(resolve));
    }, valid);
    const first = request.select('old');
    const second = request.select('new');
    expect(signals[0].aborted).toBe(true);
    resolves[1]('new result');
    await second;
    resolves[0]('stale result');
    await first;
    expect(request.state.data).toBe('new result');
    request.clear();
    expect(request.state.data).toBeNull();
  });
  it('clears previous content before failure, supports retry and rejects malformed data', async () => {
    let next: unknown = 'first';
    const request = new LatestReplayRequest(async () => {
      if (next instanceof Error) throw next;
      return next;
    }, valid);
    await request.select('one');
    expect(request.state.data).toBe('first');
    next = new ReplayLoadFailure('denied');
    await request.select('two');
    expect(request.state).toEqual({ status: 'error', data: null, failure: 'denied' });
    next = 'retry';
    await request.select('two');
    expect(request.state.data).toBe('retry');
    next = 15;
    await request.select('two');
    expect(request.state.failure).toBe('malformed');
    next = new ReplayLoadFailure('deleted');
    await request.select('two');
    expect(request.state.data).toBeNull();
    next = new Error('private body must not leak');
    await request.select('two');
    expect(request.state.failure).toBe('network');
    await request.select('');
    expect(request.state.status).toBe('empty');
  });
});
