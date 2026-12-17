/** P4-private display shape, not a shared API contract or a pause detector. */
export interface PauseInterval {
  readonly startMs: number;
  readonly endMs: number;
}
export interface SuppliedPause {
  readonly durationMs: number | null;
  readonly reason?: string;
  readonly version: string;
  readonly intervals?: readonly PauseInterval[];
}

/** Validate supplied results for display only; never infer holds from frames. */
export function suppliedPauseView(pause: SuppliedPause, attemptEndMs: number) {
  const unavailable = (reason: string) => ({
    durationMs: null,
    reason,
    intervals: [] as readonly PauseInterval[],
  });
  if (pause.durationMs === null) return unavailable(pause.reason ?? 'not measured');
  if (
    !Number.isFinite(pause.durationMs) ||
    pause.durationMs < 0 ||
    pause.durationMs > attemptEndMs ||
    !pause.version.trim()
  ) {
    return unavailable('invalid supplied pause result');
  }
  const intervals = pause.intervals ?? [];
  if (!Array.isArray(intervals)) return unavailable('invalid supplied pause intervals');
  let previousEnd = -1;
  let longest = 0;
  for (const interval of intervals) {
    if (
      !interval ||
      !Number.isFinite(interval.startMs) ||
      !Number.isFinite(interval.endMs) ||
      interval.startMs < 0 ||
      interval.endMs <= interval.startMs ||
      interval.endMs > attemptEndMs ||
      interval.startMs < previousEnd
    )
      return unavailable('invalid supplied pause intervals');
    previousEnd = interval.endMs;
    longest = Math.max(longest, interval.endMs - interval.startMs);
  }
  if (intervals.length && Math.abs(longest - pause.durationMs) > 1e-6) {
    return unavailable('inconsistent supplied pause duration');
  }
  return { durationMs: pause.durationMs, reason: undefined, intervals };
}
