import { useMemo, useState } from 'react';
import { Notice, PageHeader } from '../../src/shared/components';
import { ReplayWorkspace } from '../../src/features/replay/components/ReplayWorkspace';
import type { ReplayViewState } from '../../src/features/replay/components/ReplayWorkspace';
import type { OriginalReplayProps } from '../../src/features/replay/components/OriginalReplayPlayer';
import { computedAlignment, syntheticComparison, syntheticDifferences } from './syntheticSketch';

export function Poc() {
  const [scenario, setScenario] = useState('complete');
  const input = useMemo(() => {
    const source: OriginalReplayProps = syntheticComparison();
    if (scenario === 'missing') {
      source.attempt = source.attempt.map((frame, i) =>
        i === 30 ? { ...frame, usable: false, points: [] } : frame,
      );
      source.pause = {
        durationMs: null,
        version: source.pause.version,
        reason: 'Synthetic missing-frame scenario; measurement withheld',
        intervals: [],
      };
    }
    return source;
  }, [scenario]);
  const sourceKey = `labelled-synthetic-${scenario}`;
  const blocked = ['loading', 'rejected', 'denied', 'deleted', 'malformed'].includes(scenario);
  const state: ReplayViewState = blocked
    ? {
        sourceKey,
        status: scenario as 'loading' | 'rejected' | 'denied' | 'deleted' | 'malformed',
        reason: 'Synthetic UI state, not a server response.',
      }
    : {
        sourceKey,
        status: ['incomplete', 'missing', 'no-alignment'].includes(scenario) ? 'incomplete' : 'ready',
        gate: 'ASSESSABLE',
        input,
        alignment: scenario === 'no-alignment' ? null : computedAlignment,
        differences: syntheticDifferences(),
        evidence: [
          {
            id: 'synthetic-pause-experiment',
            source: 'MEASURED',
            label: 'Synthetic original-time pause',
            text:
              input.pause.durationMs === null
                ? null
                : 'Supplied backend experiment result; synthetic input only.',
            version: input.pause.version,
            uncertainty: 'Synthetic logic only; no real-camera calibration.',
            measurement: { kind: 'pause_duration', value: input.pause.durationMs, unit: 'ms' },
            unavailableReason: input.pause.reason,
            refs:
              scenario === 'missing'
                ? [{ label: 'No backend result for injected missing display frame', resolved: false }]
                : [
                    {
                      label: 'Phase 03 experiment',
                      resolved: true,
                      target: {
                        kind: 'experiment',
                        id: 'P4_PHASE03_PAUSE_EXPERIMENT',
                        field: 'paused_attempt.duration_ms',
                        version: input.pause.version,
                      },
                    },
                  ],
          },
        ],
      };
  return (
    <main style={{ maxWidth: 1080, margin: '0 auto', padding: '24px', display: 'grid', gap: '20px' }}>
      <PageHeader
        eyebrow="P4 test harness"
        title="Synthetic MotionMirror PoC"
        description="Local drawing fixtures and executed DTW output — not a recorded trainee or a webcam assessment."
      />
      <Notice tone="neutral" title="Synthetic data only">
        Test-only stick-figure drawing, arbitrary joint IDs and a shared 0–100 display space. P3’s approved
        landmark map and projection are pending. No camera, identity or saved-session API is used.
      </Notice>
      <label>
        Test scenario{' '}
        <select value={scenario} onChange={(event) => setScenario(event.target.value)}>
          <option value="complete">Complete synthetic inputs</option>
          <option value="missing">Missing attempt frame at 1.000 s</option>
          <option value="no-alignment">Alignment unavailable</option>
          {['empty', 'loading', 'rejected', 'incomplete', 'denied', 'deleted', 'malformed'].map((status) => (
            <option key={status} value={status}>
              {status} (synthetic UI state)
            </option>
          ))}
        </select>
      </label>
      <ReplayWorkspace selectedSourceKey={scenario === 'empty' ? null : sourceKey} state={state} />
      <p>
        Original angle inputs: reference 61 samples / 2.000 s; attempt 106 samples / 3.500 s. Phase pairing
        uses the actual Phase 02 Python path. Pause is supplied from the Phase 03 experiment. These are
        separate synthetic algorithm and drawing checks, not integrated real-camera evidence.
      </p>
    </main>
  );
}
