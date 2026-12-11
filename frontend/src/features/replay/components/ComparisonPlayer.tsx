import { useMemo, useState } from 'react';
import { Tabs } from '../../../shared/components';
import { useReplayClock } from '../hooks/useReplayClock';
import { resolvePhasePath } from '../lib/phaseTimeline';
import type { PhasePath } from '../lib/phaseTimeline';
import { DualSkeletonPreview } from './DualSkeletonPreview';
import { OriginalReplayPlayer } from './OriginalReplayPlayer';
import type { OriginalReplayProps } from './OriginalReplayPlayer';
import { ReplayTimeline } from './ReplayTimeline';

function PhasePlayer({ input, alignment }: { input: OriginalReplayProps; alignment: PhasePath | null }) {
  const resolved = useMemo(() => {
    try {
      return alignment ? resolvePhasePath(input.reference, input.attempt, alignment) : null;
    } catch {
      return null;
    }
  }, [input.reference, input.attempt, alignment]);
  // Internal display pace: 10 path steps/second; not the original exercise clock.
  const controller = useReplayClock(Math.max(0, (resolved?.length ?? 1) - 1) * 100, resolved ?? input);
  if (!resolved) return <p role="alert">Aligned replay unavailable. Original timing may still be viewed.</p>;
  const index = Math.min(resolved.length - 1, Math.round(controller.state.position / 100));
  const pair = resolved[index];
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
        {input.pause.durationMs === null ? 'Unavailable' : `${(input.pause.durationMs / 1000).toFixed(3)} s`}{' '}
        — {input.pause.version}
      </p>
      <ReplayTimeline controller={controller} phase />
    </div>
  );
}

export function ComparisonPlayer({
  input,
  alignment,
}: {
  input: OriginalReplayProps;
  alignment: PhasePath | null;
}) {
  const [mode, setMode] = useState('original');
  return (
    <Tabs
      label="Replay mode"
      value={mode}
      onChange={setMode}
      items={[
        { id: 'original', label: 'Original timing', content: <OriginalReplayPlayer {...input} /> },
        {
          id: 'aligned',
          label: 'DTW-aligned phase',
          content: <PhasePlayer input={input} alignment={alignment} />,
        },
      ]}
    />
  );
}
