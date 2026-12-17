import { useMemo } from 'react';
import type { DisplayEdge, DisplayFrame } from '../lib/displayFrames';
import { originalFrameAt, validateSeries } from '../lib/originalTimeline';
import { useReplayClock } from '../hooks/useReplayClock';
import { DualSkeletonPreview } from './DualSkeletonPreview';
import { ReplayTimeline } from './ReplayTimeline';
import type { Scheduler } from '../lib/playbackClock';
import { suppliedPauseView } from '../lib/suppliedPause';
import type { SuppliedPause } from '../lib/suppliedPause';
import { DifferencePlot } from './DifferencePlot';
import type { SuppliedDifference } from '../lib/suppliedDifferences';
import { DEFAULT_MAX_OBSERVATION_GAP_MS, requireObservationGap } from '../lib/observationPolicy';

export interface OriginalReplayProps {
  reference: readonly DisplayFrame[];
  attempt: readonly DisplayFrame[];
  edges: readonly DisplayEdge[];
  provenance: 'SYNTHETIC' | 'APPROVED_INPUT';
  pause: SuppliedPause;
  /** Caller-owned immutable source identity/revision; no session is invented here. */
  sourceKey?: string;
  /** Internal display policy until P3 confirms observation intervals. */
  maxObservationGapMs?: number;
  scheduler?: Scheduler;
}

/** Reusable internal-prop player; not connected to session routes or synthetic records. */
export function OriginalReplayPlayer(
  props: OriginalReplayProps & { differences?: readonly SuppliedDifference[] | null },
) {
  const input = useMemo(() => {
    try {
      validateSeries(props.reference);
      validateSeries(props.attempt);
      requireObservationGap(props.maxObservationGapMs ?? DEFAULT_MAX_OBSERVATION_GAP_MS);
      return { valid: true, sourceKey: props.sourceKey };
    } catch {
      return { valid: false, sourceKey: props.sourceKey };
    }
  }, [props.reference, props.attempt, props.sourceKey, props.maxObservationGapMs]);
  const duration = input.valid
    ? Math.max(props.reference.at(-1)?.tMs ?? 0, props.attempt.at(-1)?.tMs ?? 0)
    : 0;
  const controller = useReplayClock(duration, input, props.scheduler);
  if (!input.valid) return <p role="alert">Replay input unavailable: invalid frame sequence.</p>;
  const reference = originalFrameAt(props.reference, controller.state.position, props.maxObservationGapMs);
  const attempt = originalFrameAt(props.attempt, controller.state.position, props.maxObservationGapMs);
  const pause = suppliedPauseView(props.pause, props.attempt.at(-1)?.tMs ?? 0);
  const activePause = pause.intervals.some(
    (interval) => controller.state.position >= interval.startMs && controller.state.position < interval.endMs,
  );
  return (
    <div className="rv-replay-stage">
      <DualSkeletonPreview
        reference={reference.frame}
        attempt={attempt.frame}
        edges={props.edges}
        provenance={props.provenance}
      />
      <p>
        Reference duration: {((props.reference.at(-1)?.tMs ?? 0) / 1000).toFixed(3)} s{' '}
        {reference.finished && '(Finished)'}
      </p>
      <p>
        Attempt duration: {((props.attempt.at(-1)?.tMs ?? 0) / 1000).toFixed(3)} s{' '}
        {attempt.finished && '(Finished)'}
      </p>
      <p>
        Original-time pause:{' '}
        {pause.durationMs === null
          ? `Unavailable (${pause.reason})`
          : `${(pause.durationMs / 1000).toFixed(3)} s${pause.durationMs === 0 ? ' (No qualifying interior pause)' : ''}`}{' '}
        — {props.pause.version}
      </p>
      {pause.intervals.length > 0 && (
        <section aria-label="Measured original-time pause intervals">
          <p>Estimated pause intervals — supplied measurement, original attempt time:</p>
          <ul>
            {pause.intervals.map((interval) => (
              <li key={interval.startMs}>
                {(interval.startMs / 1000).toFixed(3)}–{(interval.endMs / 1000).toFixed(3)} s
              </li>
            ))}
          </ul>
          <p role="status">
            {activePause ? 'Within supplied pause interval' : 'Outside supplied pause intervals'}
          </p>
        </section>
      )}
      {pause.durationMs !== null && pause.durationMs > 0 && pause.intervals.length === 0 && (
        <p>Pause interval unavailable; duration supplied without endpoints.</p>
      )}
      <ReplayTimeline controller={controller} pauseIntervals={pause.intervals} />
      {props.differences ? (
        <DifferencePlot
          rows={props.differences}
          onSelect={(index) => controller.clock.seek(props.differences![index].attemptMs)}
        />
      ) : (
        <p>DTW-paired angle differences unavailable: mapped measurements were not supplied.</p>
      )}
    </div>
  );
}
