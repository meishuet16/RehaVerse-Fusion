import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import producer from '../../docs/replay/evidence/P4_PHASE10_1_PRODUCER_CASES.json';
import { originalFrameAt } from '../src/features/replay/lib/originalTimeline';
import { resolvePhasePath } from '../src/features/replay/lib/phaseTimeline';
import { savedReplayKey, validSavedSnapshot } from '../src/features/replay/lib/savedReplaySnapshot';
import { ComparisonPlayer } from '../src/features/replay/components/ComparisonPlayer';
import { DifferencePlot } from '../src/features/replay/components/DifferencePlot';

const selection = {
  sessionId: 'synthetic',
  analysisId: 'synthetic-analysis',
  referenceId: 'synthetic-reference',
  referenceRevision: 1,
};
const versions = { pipeline: 'synthetic', feature: 'synthetic', coordinates: 'synthetic' };
function snapshot(name: keyof typeof producer.cases, status = 'incomplete') {
  const source = producer.cases[name];
  return {
    ...selection,
    formatVersion: 'p4-private-saved-view-v1',
    referenceVersions: versions,
    attemptVersions: versions,
    view: {
      sourceKey: savedReplayKey(selection),
      status,
      gate: 'ASSESSABLE',
      evidence: [],
      input: {
        reference: source.frames,
        attempt: source.frames,
        edges: [],
        provenance: 'SYNTHETIC',
        pause: {
          durationMs: status === 'ready' ? 0 : null,
          version: 'synthetic',
          reason: 'Unobserved intervals',
        },
      },
      alignment: source.path,
    },
  };
}
function pathFor(name: keyof typeof producer.cases) {
  const source = producer.cases[name];
  return { source, path: { ...source.path, pairs: source.path.pairs.map(([a, b]) => [a, b] as const) } };
}

describe('Phase 10.1 actual private producer/consumer boundary', () => {
  it('rejects the actual four-frame usable-middle path and saved payload, retaining originals', () => {
    const { source, path } = pathFor('endpoints');
    expect(source.excluded).toEqual([0, 3]);
    expect(path.pairs).toEqual([
      [1, 1],
      [2, 2],
    ]);
    expect(source.coverage).toBe('PARTIAL');
    expect(() => resolvePhasePath(source.frames, source.frames, path)).toThrow(
      'partial endpoint coverage is not approved',
    );
    expect(validSavedSnapshot(snapshot('endpoints'), selection)).toBe(false);
    expect(originalFrameAt(source.frames, 0).frame).toBeNull();
    expect(originalFrameAt(source.frames, 100).frame?.frameId).toBe(1);
    expect(originalFrameAt(source.frames, 300).frame).toBeNull();
  });
  it.each(['interior', 'timestamp_gap'] as const)(
    'preserves %s gap metadata as incomplete instead of ready',
    (name) => {
      const { source, path } = pathFor(name);
      expect(source.coverage).toBe('PARTIAL');
      expect(source.gaps).toEqual([2]);
      const pairs = resolvePhasePath(source.frames, source.frames, path);
      expect(pairs.some((pair) => pair.gapBefore)).toBe(true);
      expect(validSavedSnapshot(snapshot(name), selection)).toBe(true);
      expect(validSavedSnapshot(snapshot(name, 'ready'), selection)).toBe(false);
    },
  );
  it('does not turn deliberate timestamp downsampling into a source observation gap', () => {
    const { source, path } = pathFor('dense_downsample');
    expect(source.frames).toHaveLength(31);
    expect(path.pairs).toHaveLength(3);
    expect(source.coverage).toBe('FULLY_OBSERVED');
    expect(source.gaps).toEqual([]);
    expect(resolvePhasePath(source.frames, source.frames, path).every((pair) => !pair.gapBefore)).toBe(true);
    expect(validSavedSnapshot(snapshot('dense_downsample', 'ready'), selection)).toBe(true);
  });
  it('keeps a gap only on the first transition across it, including repeated DTW mappings', () => {
    const { source } = pathFor('timestamp_gap');
    const pairs = resolvePhasePath(source.frames, source.frames, {
      algorithmVersion: 'p4-internal-angle-dtw-v1',
      pairs: [
        [0, 0],
        [1, 1],
        [2, 1],
        [2, 2],
        [3, 3],
      ],
    });
    expect(pairs.map((pair) => pair.gapBefore)).toEqual([false, false, true, true, false]);
    expect(originalFrameAt(source.frames, 800).frame).toBeNull();
  });
  it.each([250, 250.001])('uses the same configured original and phase boundary for %s ms', (gap) => {
    const frames = [0, gap].map((tMs, frameId) => ({
      frameId,
      tMs,
      usable: true,
      continuousFromPrevious: true,
      points: [],
    }));
    const path = {
      algorithmVersion: 'p4-internal-angle-dtw-v1',
      pairs: [
        [0, 0],
        [1, 1],
      ] as const,
    };
    expect(resolvePhasePath(frames, frames, path)[1].gapBefore).toBe(gap > 250);
    expect(originalFrameAt(frames, gap / 2).frame === null).toBe(gap > 250);
    expect(resolvePhasePath(frames, frames, path, 300)[1].gapBefore).toBe(false);
    expect(originalFrameAt(frames, gap / 2, 300).frame).not.toBeNull();
  });
  it('honors custom gap policy in both comparison and saved validator; invalid bounds fail', () => {
    const item = snapshot('timestamp_gap', 'ready');
    const input = { ...item.view.input, maxObservationGapMs: 2000, provenance: 'SYNTHETIC' as const };
    expect(validSavedSnapshot({ ...item, view: { ...item.view, input } }, selection)).toBe(true);
    const { source, path } = pathFor('timestamp_gap');
    expect(() => resolvePhasePath(source.frames, source.frames, path, 0)).toThrow();
    render(<ComparisonPlayer input={input} alignment={path} />);
    expect(screen.queryByText(/Partial observation coverage/)).not.toBeInTheDocument();
  });
  it('keeps endpoint rejection visible and original mode available without inventing phase samples', () => {
    const item = snapshot('endpoints');
    const { path } = pathFor('endpoints');
    render(<ComparisonPlayer input={{ ...item.view.input, provenance: 'SYNTHETIC' }} alignment={path} />);
    expect(screen.getByText(/Partial replay/)).toBeInTheDocument();
    expect(screen.getByRole('slider')).toBeEnabled();
    fireEvent.click(screen.getByRole('tab', { name: 'DTW-aligned phase' }));
    expect(screen.getByRole('alert')).toHaveTextContent('partial endpoint coverage is not approved');
    expect(screen.queryByRole('slider')).not.toBeInTheDocument();
  });
});

describe('Phase 10.1 DTW difference semantics', () => {
  const frames = [0, 100, 200].map((tMs, frameId) => ({
    frameId,
    tMs,
    usable: true,
    continuousFromPrevious: true,
    points: [],
  }));
  const path = {
    algorithmVersion: 'p4-internal-angle-dtw-v1',
    pairs: [
      [0, 0],
      [1, 1],
      [1, 2],
      [2, 2],
    ] as const,
  };
  const rows = path.pairs.map(([referenceId, attemptId], i) => ({
    referenceId,
    attemptId,
    referenceMs: frames[referenceId].tMs,
    attemptMs: frames[attemptId].tMs,
    signedDegrees: i === 1 ? null : 5,
  }));
  const input = {
    reference: frames,
    attempt: frames,
    edges: [],
    provenance: 'SYNTHETIC' as const,
    pause: { durationMs: null, version: 'synthetic', reason: 'Not supplied' },
  };

  it('labels original axis as DTW pairs, preserves null and seeks attempt time for repeated mappings', () => {
    render(<ComparisonPlayer input={input} alignment={path} differences={rows} />);
    expect(screen.getByText(/not same-time, unwarped comparisons/)).toBeInTheDocument();
    expect(
      screen.getByRole('img', { name: 'Supplied DTW-paired angle difference over original attempt time' }),
    ).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Select step 2' })).toBeDisabled();
    expect(screen.getAllByText('Unavailable').length).toBeGreaterThan(0);
    fireEvent.click(screen.getByRole('button', { name: 'Select step 3' }));
    expect(screen.getByRole('slider')).toHaveValue('200');
    expect(screen.getByText(/Original-time pause: Unavailable/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('tab', { name: 'DTW-aligned phase' }));
    expect(screen.getByText(/phase spacing does not preserve movement speed/)).toBeInTheDocument();
    expect(
      screen.getByRole('img', { name: 'Supplied DTW-paired angle difference over DTW phase' }),
    ).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Select step 4' }));
    expect(screen.getByRole('slider')).toHaveValue('300');
  });
  it('shows honest unavailable text in both modes when pairs/measurements are not supplied', () => {
    render(<ComparisonPlayer input={input} alignment={null} />);
    expect(screen.getByText(/DTW-paired angle differences unavailable/)).toBeInTheDocument();
    expect(screen.queryByRole('img', { name: /angle difference/ })).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('tab', { name: 'DTW-aligned phase' }));
    expect(screen.getByRole('alert')).toHaveTextContent('No alignment supplied');
    expect(screen.queryByRole('slider')).not.toBeInTheDocument();
  });
  it('retains null values as unavailable and draws no numeric points or segments for them', () => {
    render(<DifferencePlot rows={rows.map((row) => ({ ...row, signedDegrees: null }))} />);
    expect(screen.getByText('No measured angle differences available.')).toBeInTheDocument();
    expect(screen.queryByTestId('difference-segment')).not.toBeInTheDocument();
    expect(screen.getByRole('img', { name: /DTW-paired/ }).querySelectorAll('circle')).toHaveLength(0);
    expect(screen.getByText(/not medical correctness or recovery scores/)).toBeInTheDocument();
  });
});
