import { useEffect, useMemo, useSyncExternalStore } from 'react';
import { PlaybackClock, browserScheduler } from '../lib/playbackClock';
import type { Scheduler } from '../lib/playbackClock';

export function useReplayClock(duration: number, source: object, scheduler: Scheduler = browserScheduler) {
  // A new source creates a new clock before rendering: stale pose/time is not shown.
  const clock = useMemo(() => {
    void source;
    return new PlaybackClock(duration, scheduler);
  }, [duration, source, scheduler]);
  const state = useSyncExternalStore(clock.subscribe, clock.getSnapshot, clock.getSnapshot);
  useEffect(() => () => clock.pause(), [clock]);
  return { clock, state };
}
