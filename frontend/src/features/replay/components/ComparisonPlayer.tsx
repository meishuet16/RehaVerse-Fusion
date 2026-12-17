import { useMemo, useState } from 'react';
import { Tabs } from '../../../shared/components';
import { useReplayClock } from '../hooks/useReplayClock';
import { resolvePhasePath } from '../lib/phaseTimeline';
import type { PhasePath } from '../lib/phaseTimeline';
import type { ResolvedPhasePair } from '../lib/phaseTimeline';
import { bindDifferences } from '../lib/suppliedDifferences';
import type { SuppliedDifference } from '../lib/suppliedDifferences';
import { suppliedPauseView } from '../lib/suppliedPause';
import { DifferencePlot } from './DifferencePlot';
import { DualSkeletonPreview } from './DualSkeletonPreview';
import { OriginalReplayPlayer } from './OriginalReplayPlayer';
import type { OriginalReplayProps } from './OriginalReplayPlayer';
import { ReplayTimeline } from './ReplayTimeline';

function PhasePlayer({
  input,
  resolved,
  reason,
  differences,
}: {
  input: OriginalReplayProps;
  resolved: readonly ResolvedPhasePair[] | null;
  reason: string;
  differences: readonly SuppliedDifference[] | null;
}) {
  // Internal display pace: 10 path steps/second; not the original exercise clock.
  const controller = useReplayClock(
    Math.max(0, (resolved?.length ?? 1) - 1) * 100,
    resolved ?? input,
    input.scheduler,
  );
  if (!resolved)
    return <p role="alert">Aligned replay unavailable. {reason} Original timing may still be viewed.</p>;
  const index = Math.min(resolved.length - 1, Math.round(controller.state.position / 100));
  const pair = resolved[index];
  const pause = suppliedPauseView(input.pause, input.attempt.at(-1)?.tMs ?? 0);
  return (
    <div className="rv-replay-stage">
      <p>Phase pairing — original movement speed is not preserved.</p>
      {pair.gapBefore && (
        <p role="status">Unobserved interval before this pair — no continuous motion inferred.</p>
      )}
      <DualSkeletonPreview
        reference={pair.reference}
        attempt={pair.attempt}
        edges={input.edges}
        provenance={input.provenance}
      />
      <p>
        Original durations: reference {((input.reference.at(-1)?.tMs ?? 0) / 1000).toFixed(3)} s; attempt{' '}
        {((input.attempt.at(-1)?.tMs ?? 0) / 1000).toFixed(3)} s
      </p>
      <p>
        Original-time pause:{' '}
        {pause.durationMs === null
          ? `Unavailable (${pause.reason})`
          : `${(pause.durationMs / 1000).toFixed(3)} s${pause.durationMs === 0 ? ' (No qualifying interior pause)' : ''}`}{' '}
        — {input.pause.version}
      </p>
      <ReplayTimeline controller={controller} phase />
      {differences ? (
        <DifferencePlot
          rows={differences}
          axis="phase"
          onSelect={(step) => controller.clock.seek(step * 100)}
        />
      ) : (
        <p>Angle differences unavailable: mapped measurements were not supplied.</p>
      )}
    </div>
  );
}

export function ComparisonPlayer({
  input,
  alignment,
  differences,
}: {
  input: OriginalReplayProps;
  alignment: PhasePath | null;
  differences?: readonly SuppliedDifference[] | null;
}) {
  const [mode, setMode] = useState('original');
  const resolved = useMemo(() => {
    try {
      return alignment
        ? {
            pairs: resolvePhasePath(input.reference, input.attempt, alignment, input.maxObservationGapMs),
            reason: '',
            sourceKey: input.sourceKey,
          }
        : { pairs: null, reason: 'No alignment supplied.', sourceKey: input.sourceKey };
    } catch (error) {
      return { pairs: null, reason: error instanceof Error ? error.message : 'Invalid alignment.' };
    }
  }, [input.reference, input.attempt, input.sourceKey, input.maxObservationGapMs, alignment]);
  const bound = useMemo(() => {
    try {
      return differences && resolved.pairs ? bindDifferences(differences, resolved.pairs) : null;
    } catch {
      return null;
    }
  }, [differences, resolved]);
  return (
    <>
      {!resolved.pairs && (
        <p role="status">Partial replay: alignment unavailable. This is not a complete comparison.</p>
      )}
      {resolved.pairs?.some((pair) => pair.gapBefore) && (
        <p role="status">Partial observation coverage: aligned pairs skip unobserved intervals.</p>
      )}
      {differences && !bound && (
        <p role="status">Angle differences unavailable: invalid or missing source mapping.</p>
      )}
      <p>Changing replay mode stops playback and resets the playhead to the start.</p>
      <Tabs
        label="Replay mode"
        value={mode}
        onChange={setMode}
        items={[
          {
            id: 'original',
            label: 'Original timing',
            content: <OriginalReplayPlayer {...input} differences={bound} />,
          },
          {
            id: 'aligned',
            label: 'DTW-aligned phase',
            content: (
              <PhasePlayer
                input={input}
                resolved={resolved.pairs}
                reason={resolved.reason}
                differences={bound}
              />
            ),
          },
        ]}
      />
    </>
  );
}
