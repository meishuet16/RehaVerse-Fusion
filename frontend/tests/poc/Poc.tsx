import { useMemo, useState } from 'react';
import { Card, Notice, PageHeader } from '../../src/shared/components';
import { ComparisonPlayer } from '../../src/features/replay/components/ComparisonPlayer';
import { computedAlignment, syntheticComparison } from './syntheticSketch';

export function Poc() {
  const [scenario, setScenario] = useState('complete');
  const input = useMemo(() => {
    const source = syntheticComparison();
    if (scenario === 'missing') source.attempt[30] = { ...source.attempt[30], usable: false, points: [] };
    return source;
  }, [scenario]);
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
        </select>
      </label>
      <Card>
        <ComparisonPlayer
          key={scenario}
          input={input}
          alignment={scenario === 'no-alignment' ? null : computedAlignment}
        />
      </Card>
      <p>
        Original angle inputs: reference 61 samples / 2.000 s; attempt 106 samples / 3.500 s. Phase pairing
        uses the actual Phase 02 Python path. Pause is supplied from the Phase 03 experiment. These are
        separate synthetic algorithm and drawing checks, not integrated real-camera evidence.
      </p>
    </main>
  );
}
