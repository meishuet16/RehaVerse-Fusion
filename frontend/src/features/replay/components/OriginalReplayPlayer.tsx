import { useMemo } from 'react';
import type { DisplayEdge, DisplayFrame } from '../lib/displayFrames';
import { originalFrameAt, validateSeries } from '../lib/originalTimeline';
import { useReplayClock } from '../hooks/useReplayClock';
import { DualSkeletonPreview } from './DualSkeletonPreview';
import { ReplayTimeline } from './ReplayTimeline';

export interface OriginalReplayProps {
  reference: readonly DisplayFrame[];
  attempt: readonly DisplayFrame[];
  edges: readonly DisplayEdge[];
  provenance: 'SYNTHETIC' | 'APPROVED_INPUT';
  pause: { durationMs: number | null; reason?: string; version: string };
}

/** Reusable internal-prop player; not connected to session routes or synthetic records. */
export function OriginalReplayPlayer(props: OriginalReplayProps) {
  const input = useMemo(() => {
    try {
      validateSeries(props.reference);
      validateSeries(props.attempt);
      return { valid: true };
    } catch {
      return { valid: false };
    }
  }, [props.reference, props.attempt]);
  const duration = input.valid
    ? Math.max(props.reference.at(-1)?.tMs ?? 0, props.attempt.at(-1)?.tMs ?? 0)
    : 0;
  const controller = useReplayClock(duration, input);
  if (!input.valid) return <p role="alert">Replay input unavailable: invalid frame sequence.</p>;
  const reference = originalFrameAt(props.reference, controller.state.position);
  const attempt = originalFrameAt(props.attempt, controller.state.position);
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
        {props.pause.durationMs === null
          ? `Unavailable (${props.pause.reason ?? 'not measured'})`
          : `${(props.pause.durationMs / 1000).toFixed(3)} s`}{' '}
        — {props.pause.version}
      </p>
      <ReplayTimeline controller={controller} />
    </div>
  );
}
