import { act, fireEvent, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { resolvePhasePath } from '../src/features/replay/lib/phaseTimeline';
import type { PhasePath } from '../src/features/replay/lib/phaseTimeline';
import { bindDifferences } from '../src/features/replay/lib/suppliedDifferences';
import { ComparisonPlayer } from '../src/features/replay/components/ComparisonPlayer';
import { EvidencePanel } from '../src/features/replay/components/EvidencePanel';
import type { EvidenceEntry } from '../src/features/replay/components/EvidencePanel';
import { ReplayWorkspace } from '../src/features/replay/components/ReplayWorkspace';
import type { ReplayViewState } from '../src/features/replay/components/ReplayWorkspace';
import type { DisplayFrame } from '../src/features/replay/lib/displayFrames';
import { computedAlignment, syntheticComparison, syntheticDifferences } from './poc/syntheticSketch';

const version = 'p4-internal-angle-dtw-v1';
const frame = (frameId: number, tMs: number, usable = true): DisplayFrame => ({
  frameId,
  tMs,
  usable,
  continuousFromPrevious: true,
  points: [],
});
const path: PhasePath = {
  algorithmVersion: version,
  pairs: [
    [10, 30],
    [10, 80],
    [50, 90],
  ],
};
const refs = [frame(10, 0), frame(50, 200)],
  attempts = [frame(30, 0), frame(80, 100), frame(90, 200)];
const entry: EvidenceEntry = {
  id: 'test-only',
  label: 'Supplied test evidence',
  source: 'MEASURED',
  text: 'Evidence from selected input',
  version: 'test-v1',
  uncertainty: 'Synthetic logic only',
  refs: [],
};
function scheduler() {
  let now = 0,
    id = 0;
  const pending = new Map<number, (t: number) => void>();
  return {
    pending,
    now: () => now,
    request: (fn: (t: number) => void) => {
      pending.set(++id, fn);
      return id;
    },
    cancel: (key: number) => {
      pending.delete(key);
    },
    advance: (ms: number) => {
      now += ms;
      const callbacks = [...pending.values()];
      pending.clear();
      callbacks.forEach((fn) => fn(now));
    },
  };
}

describe('Phase 07 mapping validation and supplied difference provenance', () => {
  it('rejects malformed usability flags instead of treating truthy values as valid masks', () => {
    expect(() =>
      resolvePhasePath([{ ...refs[0], usable: 'yes' } as unknown as DisplayFrame, refs[1]], attempts, path),
    ).toThrow();
  });
  it('preserves sparse original IDs and repeated frames, and marks skipped unusable observations', () => {
    const pairs = resolvePhasePath(refs, attempts, path);
    expect(pairs.map((p) => p.reference.frameId)).toEqual([10, 10, 50]);
    const skipped = resolvePhasePath(
      [frame(10, 0), frame(20, 50, false), frame(50, 100)],
      [frame(30, 0), frame(90, 100)],
      {
        algorithmVersion: version,
        pairs: [
          [10, 30],
          [50, 90],
        ],
      },
    );
    expect(skipped[1].gapBefore).toBe(true);
    expect(pairs[1].gapBefore).toBe(false);
  });
  it.each([
    null,
    { algorithmVersion: version, pairs: null },
    { algorithmVersion: version, pairs: [] },
    {
      algorithmVersion: version,
      pairs: [
        [10, 30, 0],
        [50, 90],
      ],
    },
    {
      algorithmVersion: version,
      pairs: [
        [10, 30],
        [10.5, 80],
        [50, 90],
      ],
    },
    {
      algorithmVersion: version,
      pairs: [
        [10, 30],
        [-1, 80],
        [50, 90],
      ],
    },
    {
      algorithmVersion: version,
      pairs: [
        [10, 30],
        [50, 90],
        [10, 80],
        [50, 90],
      ],
    },
    { algorithmVersion: version, pairs: Array.from({ length: 601 }, () => [10, 30]) },
  ])('rejects malformed or excessive path without a replacement: %j', (bad) => {
    expect(() => resolvePhasePath(refs, attempts, bad as unknown as PhasePath)).toThrow();
  });
  it('binds the actual Python path and angle-channel differences without mutating inputs', () => {
    const input = syntheticComparison(),
      rows = syntheticDifferences();
    const before = JSON.stringify({ input, rows, computedAlignment });
    const pairs = resolvePhasePath(input.reference, input.attempt, computedAlignment);
    const bound = bindDifferences(rows, pairs);
    expect(bound).toHaveLength(106);
    expect(bound.every((row) => row.signedDegrees === 0)).toBe(true); // actual known Appendix B fixture
    expect(bound[60]).toMatchObject({ referenceMs: 500, attemptMs: 2000, signedDegrees: 0 });
    expect(JSON.stringify({ input, rows, computedAlignment })).toBe(before);
    expect(bound[0]).not.toBe(rows[0]);
  });
  it('rejects mismatched differences and retains nulls/gap breaks without imputing', () => {
    const pairs = resolvePhasePath(refs, attempts, path);
    const rows = pairs.map((pair, i) => ({
      referenceId: pair.reference.frameId,
      attemptId: pair.attempt.frameId,
      referenceMs: pair.reference.tMs,
      attemptMs: pair.attempt.tMs,
      signedDegrees: i === 1 ? null : -15,
    }));
    expect(bindDifferences(rows, pairs)[1].signedDegrees).toBeNull();
    for (const bad of [
      [],
      rows.slice(1),
      [{ ...rows[0], referenceId: 0 }, ...rows.slice(1)],
      [{ ...rows[0], referenceMs: 1 }, ...rows.slice(1)],
      [{ ...rows[0], signedDegrees: NaN }, ...rows.slice(1)],
    ]) {
      expect(() => bindDifferences(bad, pairs)).toThrow();
    }
  });
});

describe('Phase 07 controlled modes and selectable differences', () => {
  it('seeks real paired originals from the table, switches axes/magnitude, keeps original pause and resets clocks', async () => {
    const input = syntheticComparison(),
      schedule = scheduler();
    const view = render(
      <ComparisonPlayer
        input={{ ...input, scheduler: schedule, sourceKey: 'one' }}
        alignment={computedAlignment}
        differences={syntheticDifferences()}
      />,
    );
    const originalTab = screen.getByRole('tab', { name: 'Original timing' });
    originalTab.focus();
    await userEvent.keyboard('{ArrowRight}');
    expect(screen.getByRole('tab', { name: 'DTW-aligned phase' })).toHaveAttribute('aria-selected', 'true');
    // Avoid computing accessible names for all 106 table buttons on every lookup.
    // Still verify the target's accessible name and exercise the same interaction.
    const selectedStep = screen.getByText('Select step 61', { selector: 'button' });
    expect(selectedStep).toHaveAccessibleName('Select step 61');
    await userEvent.click(selectedStep);
    expect(screen.getByRole('slider')).toHaveValue('6000');
    expect(screen.getByText('Original time: 0.500 s')).toBeInTheDocument();
    expect(screen.getByText('Original time: 2.000 s')).toBeInTheDocument();
    expect(screen.getByText(/Original-time pause: 1.500 s/)).toBeInTheDocument();
    expect(
      screen.getByRole('img', { name: 'Supplied DTW-paired angle difference over DTW phase' }),
    ).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText('Difference display'), { target: { value: 'absolute' } });
    expect(screen.getByText(/absolute magnitude/)).toBeInTheDocument();
    await userEvent.click(screen.getByLabelText('Play', { selector: 'button' }));
    expect(schedule.pending.size).toBe(1);
    fireEvent.click(screen.getByRole('tab', { name: 'Original timing' }));
    expect(schedule.pending.size).toBe(0);
    expect(screen.getByRole('slider')).toHaveValue('0');
    fireEvent.click(screen.getByText('Select step 61', { selector: 'button' }));
    expect(screen.getByRole('slider')).toHaveValue('2000');
    fireEvent.click(screen.getByRole('tab', { name: 'DTW-aligned phase' }));
    fireEvent.click(screen.getByLabelText('Play', { selector: 'button' }));
    act(() => schedule.advance(100));
    expect(schedule.pending.size).toBe(1);
    view.rerender(
      <ComparisonPlayer
        input={{ ...input, scheduler: schedule, sourceKey: 'two' }}
        alignment={computedAlignment}
        differences={syntheticDifferences()}
      />,
    );
    expect(schedule.pending.size).toBe(0);
    expect(screen.getByRole('slider')).toHaveValue('0');
    view.unmount();
    expect(schedule.pending.size).toBe(0);
  });
  it('breaks lines across supplied gaps/nulls; shows signed and absolute values without geometry', () => {
    const input = {
      reference: refs,
      attempt: attempts,
      edges: [],
      provenance: 'SYNTHETIC' as const,
      pause: { durationMs: 0, version: 'test' },
    };
    const rows = [
      { referenceId: 10, attemptId: 30, referenceMs: 0, attemptMs: 0, signedDegrees: -15 },
      { referenceId: 10, attemptId: 80, referenceMs: 0, attemptMs: 100, signedDegrees: 5, gapBefore: true },
      { referenceId: 50, attemptId: 90, referenceMs: 200, attemptMs: 200, signedDegrees: null },
    ];
    render(<ComparisonPlayer input={input} alignment={path} differences={rows} />);
    expect(screen.queryByTestId('difference-segment')).not.toBeInTheDocument();
    expect(screen.getByText('-15.00')).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText('Difference display'), { target: { value: 'absolute' } });
    expect(screen.getByText('15.00')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Select step 3' })).toBeDisabled();
    expect(screen.getByText('Unobserved interval before this pair')).toBeInTheDocument();
  });
  it('leaves valid original view explicitly partial, with reason and no fake aligned scrubber', () => {
    render(
      <ComparisonPlayer
        input={syntheticComparison()}
        alignment={{ ...computedAlignment, algorithmVersion: 'unsupported' }}
      />,
    );
    expect(screen.getByText(/Partial replay/)).toBeInTheDocument();
    expect(screen.getByRole('slider')).toBeEnabled();
    fireEvent.click(screen.getByRole('tab', { name: 'DTW-aligned phase' }));
    expect(screen.getByRole('alert')).toHaveTextContent('incompatible internal version');
    expect(screen.queryByRole('slider')).not.toBeInTheDocument();
  });
});

describe('Phase 07 source labels and controlled server states', () => {
  it('shows distinct lean definitions, supplied rules/config/strength, unresolved structured refs and uncertainty', () => {
    render(
      <EvidencePanel
        entries={[
          { ...entry, id: 'abs', measurement: { kind: 'trunk_lean_absolute', value: 10, unit: 'deg' } },
          {
            ...entry,
            id: 'rel',
            measurement: { kind: 'trunk_lean_reference_difference', value: 0, unit: 'deg' },
            refs: [
              {
                label: 'feature ref',
                resolved: false,
                target: { kind: 'feature', id: 'input-analysis', field: 'lean', version: 'v2' },
              },
            ],
          },
          {
            ...entry,
            id: 'fuzzy',
            source: 'FUZZY_RULE',
            fuzzy: {
              priority: 'LOW',
              configVersion: 'rules-v2',
              rules: [{ id: 'R1', strength: 0, antecedents: ['range: small', 'pause: short'] }],
            },
          },
          {
            ...entry,
            id: 'missing',
            text: null,
            unavailableReason: 'missing capture',
            measurement: { kind: 'range_deficit', value: null, unit: 'deg' },
          },
        ]}
      />,
    );
    expect(screen.getByText('Absolute trunk lean relative to vertical: 10 deg')).toBeInTheDocument();
    expect(screen.getByText('Trunk lean difference relative to reference: 0 deg')).toBeInTheDocument();
    expect(screen.getByText(/feature ref.*input-analysis.*Source unavailable/)).toBeInTheDocument();
    expect(screen.getByText('Review priority: Low')).toBeInTheDocument();
    expect(screen.getByText('Rule configuration: rules-v2')).toBeInTheDocument();
    expect(
      screen.getByText(/Rule R1; strength 0.000; antecedents: range: small; pause: short/),
    ).toBeInTheDocument();
    expect(screen.getByText('Unavailable (missing capture)')).toBeInTheDocument();
  });
  it('requires approved enabled live output and withholds malformed evidence without invented sources', () => {
    const learned: EvidenceEntry = { ...entry, source: 'LEARNED_ESTIMATE', label: 'Supplied live output' };
    const view = render(<EvidencePanel entries={[learned]} liveModelEnabled />);
    expect(screen.getByText('No feedback available.')).toBeInTheDocument();
    view.rerender(<EvidencePanel entries={[learned]} liveModelEnabled liveModelApproved />);
    expect(screen.getByText('Supplied live output')).toBeInTheDocument();
    view.rerender(
      <EvidencePanel entries={[{ ...entry, source: 'invented-source' } as unknown as EvidenceEntry]} />,
    );
    expect(screen.getByRole('alert')).toHaveTextContent('malformed evidence');
    expect(screen.queryByText('Evidence from selected input')).not.toBeInTheDocument();
    view.rerender(
      <EvidencePanel
        entries={[{ ...entry, measurement: { kind: 'range_deficit', value: NaN, unit: 'deg' } }]}
      />,
    );
    expect(screen.getByText('No feedback available.')).toBeInTheDocument();
  });
  it('handles null payloads and invalid supplied rule strengths without claiming priority', () => {
    const view = render(<EvidencePanel entries={null as unknown as EvidenceEntry[]} />);
    expect(screen.getByRole('alert')).toHaveTextContent('malformed evidence');
    view.rerender(
      <EvidencePanel
        entries={[
          {
            ...entry,
            source: 'FUZZY_RULE',
            fuzzy: {
              priority: 'HIGH',
              configVersion: 'invalid-test',
              rules: [{ id: 'R1', strength: 2, antecedents: [] }],
            },
          },
        ]}
      />,
    );
    expect(screen.queryByText('Review priority: High')).not.toBeInTheDocument();
    expect(screen.getByText('No feedback available.')).toBeInTheDocument();
  });
  const ready = (): Extract<ReplayViewState, { status: 'ready' | 'incomplete' }> => ({
    sourceKey: 'old',
    status: 'ready',
    gate: 'ASSESSABLE',
    input: syntheticComparison(),
    alignment: computedAlignment,
    evidence: [entry],
  });
  it.each(['loading', 'rejected', 'denied', 'deleted', 'malformed', 'network'] as const)(
    'does not display feedback for %s',
    (status) => {
      render(<ReplayWorkspace selectedSourceKey="new" state={{ sourceKey: 'new', status }} />);
      expect(screen.queryByRole('slider')).not.toBeInTheDocument();
      expect(screen.queryByText(entry.text!)).not.toBeInTheDocument();
    },
  );
  it('hides old source immediately, clears panels on source change, respects rejection and malformed/empty input', () => {
    const view = render(<ReplayWorkspace selectedSourceKey="old" state={ready()} />);
    fireEvent.click(screen.getByRole('tab', { name: 'Evidence' }));
    expect(screen.getByText(entry.text!)).toBeInTheDocument();
    view.rerender(<ReplayWorkspace selectedSourceKey="new" state={ready()} />);
    expect(screen.queryByText(entry.text!)).not.toBeInTheDocument();
    expect(screen.getByText('Loading selected session…')).toBeInTheDocument();
    const state = ready();
    view.rerender(
      <ReplayWorkspace
        selectedSourceKey="new"
        state={{ ...state, sourceKey: 'new', status: 'incomplete', reason: 'No fuzzy result' }}
      />,
    );
    expect(screen.getByText('Incomplete analysis')).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: 'Replay' })).toHaveAttribute('aria-selected', 'true');
    view.rerender(
      <ReplayWorkspace
        selectedSourceKey="new"
        state={{ ...state, sourceKey: 'new', gate: 'UNASSESSABLE' }}
      />,
    );
    expect(screen.getByRole('alert')).toHaveTextContent('Unable to assess');
    view.rerender(<ReplayWorkspace selectedSourceKey={null} state={state} />);
    expect(screen.getByText('No session selected.')).toBeInTheDocument();
    if (state.status === 'ready')
      view.rerender(
        <ReplayWorkspace
          selectedSourceKey="old"
          state={{ ...state, input: { ...state.input, reference: [frame(0, NaN)] } }}
        />,
      );
    expect(screen.getByRole('alert')).toHaveTextContent('invalid payload');
    view.rerender(
      <ReplayWorkspace
        selectedSourceKey="old"
        state={{ ...state, input: { ...state.input, pause: null } } as unknown as ReplayViewState}
      />,
    );
    expect(screen.getByRole('alert')).toHaveTextContent('invalid payload');
  });
});
