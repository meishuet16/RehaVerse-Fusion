import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { resolvePhasePath } from '../src/features/replay/lib/phaseTimeline';
import { ComparisonPlayer } from '../src/features/replay/components/ComparisonPlayer';
import { EvidencePanel, DifferenceTable } from '../src/features/replay/components/EvidencePanel';
import { DifferencePlot } from '../src/features/replay/components/DifferencePlot';
import type { DisplayFrame } from '../src/features/replay/lib/displayFrames';

const version = 'p4-internal-angle-dtw-v1';
function frames(name: string): DisplayFrame[] {
  const fixture = JSON.parse(readFileSync(resolve(__dirname, '../../fixtures/synthetic', name), 'utf8'));
  return fixture.t_ms.map((tMs: number, i: number) => ({
    frameId: i,
    tMs,
    usable: true,
    continuousFromPrevious: true,
    points: [],
  }));
}

describe('actual computed synthetic DTW path', () => {
  it('breaks the plot across missing values and uses keyboard-selectable rows', () => {
    let selected = -1;
    const rows = [0, 2, null, -5].map((value, i) => ({
      referenceId: i,
      attemptId: i,
      referenceMs: i * 100,
      attemptMs: i * 100,
      signedDegrees: value,
    }));
    render(
      <DifferencePlot
        rows={rows}
        onSelect={(i) => {
          selected = i;
        }}
      />,
    );
    expect(screen.getAllByTestId('difference-segment')).toHaveLength(1);
    fireEvent.click(screen.getByRole('button', { name: 'Select step 4' }));
    expect(selected).toBe(3);
  });
  it('uses the executed Python path and preserves repeated mapping and both original clocks', () => {
    const result = JSON.parse(
      readFileSync(resolve(__dirname, '../../docs/replay/evidence/P4_APPENDIX_B.json'), 'utf8').replace(
        /^\uFEFF/,
        '',
      ),
    );
    const reference = frames('angle_reference_61.json'),
      attempt = frames('angle_paused_106.json');
    const path = { algorithmVersion: version, pairs: result.path };
    const pairs = resolvePhasePath(reference, attempt, path);
    expect(pairs).toHaveLength(106);
    expect(pairs.filter((p) => p.reference.frameId === 15).length).toBe(46);
    expect(pairs.at(-1)?.attempt.tMs).toBe(3500);
    render(
      <ComparisonPlayer
        input={{
          reference,
          attempt,
          edges: [],
          provenance: 'SYNTHETIC',
          pause: { durationMs: result.pause_ms, version: 'executed-synthetic' },
        }}
        alignment={path}
      />,
    );
    fireEvent.click(screen.getByRole('tab', { name: 'DTW-aligned phase' }));
    fireEvent.change(screen.getByRole('slider', { name: 'Phase position' }), { target: { value: '10500' } });
    expect(screen.getByText('Original time: 2.000 s')).toBeInTheDocument();
    expect(screen.getByText('Original time: 3.500 s')).toBeInTheDocument();
    expect(screen.getByText(/Original-time pause: 1.500 s/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('tab', { name: 'Original timing' }));
    expect(screen.getByRole('slider')).toHaveValue('0');
  });
  it('rejects invalid IDs, repeated pairs, versions and endpoint mismatches', () => {
    const seq = frames('angle_reference_61.json');
    for (const path of [
      {
        algorithmVersion: 'unknown',
        pairs: [
          [0, 0],
          [60, 60],
        ] as const,
      },
      {
        algorithmVersion: version,
        pairs: [
          [0, 0],
          [90, 90],
          [60, 60],
        ] as const,
      },
      {
        algorithmVersion: version,
        pairs: [
          [0, 0],
          [0, 0],
          [60, 60],
        ] as const,
      },
      {
        algorithmVersion: version,
        pairs: [
          [1, 1],
          [60, 60],
        ] as const,
      },
    ])
      expect(() => resolvePhasePath(seq, seq, path)).toThrow();
  });
  it('keeps unavailable feedback/source distinct, omits disabled learned estimates and escapes text', () => {
    render(
      <>
        <EvidencePanel
          entries={[
            {
              id: 'm',
              source: 'MEASURED',
              label: 'Absolute trunk lean',
              text: null,
              version: 'v1',
              uncertainty: 'Tracking limitation',
              refs: [{ label: 'feature', resolved: false }],
            },
            {
              id: 'h',
              source: 'HUMAN_NOTE',
              label: 'Human note',
              text: '<script>unsafe</script>',
              version: 'v1',
              uncertainty: '',
              refs: [],
            },
            {
              id: 'l',
              source: 'LEARNED_ESTIMATE',
              label: 'Disabled model',
              text: 'must not display',
              version: 'v1',
              uncertainty: '',
              refs: [],
            },
          ]}
        />
        <DifferenceTable
          rows={[
            { referenceId: 10, attemptId: 90, referenceMs: 500, attemptMs: 1500, signedDegrees: -15 },
            { referenceId: 20, attemptId: 99, referenceMs: 700, attemptMs: 1700, signedDegrees: null },
          ]}
        />
      </>,
    );
    expect(screen.getByText('feature — Source unavailable')).toBeInTheDocument();
    expect(screen.queryByText('Disabled model')).not.toBeInTheDocument();
    expect(screen.getByText('<script>unsafe</script>')).toBeInTheDocument();
    expect(document.querySelector('script')).toBeNull();
    expect(screen.getByText('-15.00')).toBeInTheDocument();
  });
});
