import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { ReplayWorkspace } from '../src/features/replay/components/ReplayWorkspace';
import type { ReplayViewState } from '../src/features/replay/components/ReplayWorkspace';
import { savedReplayKey, validSavedSnapshot } from '../src/features/replay/lib/savedReplaySnapshot';
import { computedAlignment, syntheticComparison } from './poc/syntheticSketch';

const selection = {
  sessionId: 'synthetic-final',
  analysisId: 'synthetic-analysis',
  referenceId: 'synthetic-reference',
  referenceRevision: 1,
};
function view(): Extract<ReplayViewState, { status: 'ready' | 'incomplete' }> {
  return {
    sourceKey: savedReplayKey(selection),
    status: 'ready',
    gate: 'ASSESSABLE',
    input: syntheticComparison(),
    alignment: computedAlignment,
    evidence: [],
  };
}
function snapshot(state: ReplayViewState) {
  const versions = { pipeline: 'synthetic', feature: 'synthetic', coordinates: 'synthetic' };
  return {
    ...selection,
    formatVersion: 'p4-private-saved-view-v1',
    referenceVersions: versions,
    attemptVersions: versions,
    view: state,
  };
}

describe('Phase 10.2 private ready vs incomplete semantics', () => {
  it('rejects a ready saved snapshot without alignment but retains explicit incomplete original replay', () => {
    const state = { ...view(), alignment: null };
    expect(validSavedSnapshot(snapshot(state), selection)).toBe(false);
    expect(validSavedSnapshot(snapshot({ ...state, status: 'incomplete' }), selection)).toBe(true);
  });
  it.each(['pause', 'intervals', 'single-frame', 'gap'] as const)(
    'requires complete %s for ready without manufacturing output',
    (kind) => {
      const state = view();
      if (kind === 'pause')
        state.input = {
          ...state.input,
          pause: { durationMs: null, version: 'synthetic', reason: 'Not measured' },
        };
      if (kind === 'intervals')
        state.input = { ...state.input, pause: { durationMs: 1500, version: 'synthetic' } };
      if (kind === 'single-frame') {
        state.input = {
          ...state.input,
          reference: [state.input.reference[0]],
          attempt: [state.input.attempt[0]],
          pause: { durationMs: 0, version: 'synthetic' },
        };
        state.alignment = { algorithmVersion: computedAlignment.algorithmVersion, pairs: [[0, 0]] };
      }
      if (kind === 'gap')
        state.input = {
          ...state.input,
          attempt: state.input.attempt.map((frame, i) =>
            i === 30 ? { ...frame, continuousFromPrevious: false } : frame,
          ),
        };
      expect(validSavedSnapshot(snapshot(state), selection)).toBe(false);
      expect(validSavedSnapshot(snapshot({ ...state, status: 'incomplete' }), selection)).toBe(true);
    },
  );
  it('accepts a fully supplied ready view and measured zero pause without interval markers', () => {
    const state = view();
    expect(validSavedSnapshot(snapshot(state), selection)).toBe(true);
    expect(
      validSavedSnapshot(
        snapshot({
          ...state,
          input: { ...state.input, pause: { durationMs: 0, version: 'synthetic', intervals: [] } },
        }),
        selection,
      ),
    ).toBe(true);
  });
  it('labels direct controlled ready props as incomplete when a mandatory component is absent', () => {
    const state = { ...view(), alignment: null };
    render(<ReplayWorkspace selectedSourceKey={state.sourceKey} state={state} />);
    expect(screen.getByText('Incomplete analysis')).toBeInTheDocument();
    expect(screen.getByRole('slider')).toBeEnabled();
    fireEvent.click(screen.getByRole('tab', { name: 'DTW-aligned phase' }));
    expect(screen.getByRole('alert')).toHaveTextContent('No alignment supplied');
    expect(screen.queryByRole('slider')).not.toBeInTheDocument();
  });
  it('preserves rejected state without carrying hidden input or converting it to numeric success', () => {
    const rejected = {
      sourceKey: savedReplayKey(selection),
      status: 'rejected' as const,
      reason: 'Synthetic gate rejection',
    };
    expect(validSavedSnapshot(snapshot(rejected), selection)).toBe(true);
    expect(
      validSavedSnapshot(
        snapshot({ ...rejected, input: view().input } as unknown as ReplayViewState),
        selection,
      ),
    ).toBe(false);
    render(<ReplayWorkspace selectedSourceKey={rejected.sourceKey} state={rejected} />);
    expect(screen.getByRole('alert')).toHaveTextContent('Unable to assess');
    expect(screen.queryByRole('slider')).not.toBeInTheDocument();
  });
});
