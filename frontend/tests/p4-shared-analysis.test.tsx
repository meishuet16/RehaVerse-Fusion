import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import exampleText from '../../contracts/shared/v1/examples/replay-unavailable.json?raw';
import type { AnalysisView, Binding } from '../../contracts/shared/v1/shared';
import { adaptSharedReplay } from '../src/features/replay/lib/sharedAnalysisAdapter';
import type { DisplayProjection } from '../src/features/replay/lib/sharedAnalysisAdapter';
import { validSavedSnapshot } from '../src/features/replay/lib/savedReplaySnapshot';
import { ReplayWorkspace } from '../src/features/replay/components/ReplayWorkspace';
import { createSharedReplayProvider } from '../src/features/replay/lib/sharedReplayProvider';

// Isolated synthetic display fixture. The points are predeclared screen values,
// and this test projector is never registered in the application.
const projection: DisplayProjection = {
  version: 'test-display-v1',
  project: (frame) =>
    frame.landmarks.map((p, i) => ({
      id: p.id,
      x: 20 + i * 15,
      y: 40,
      usable: true,
    })),
};
function fixture(exercise: Binding['exercise_id'] = 'FORWARD_ARM_RAISE') {
  const response = JSON.parse(exampleText) as { data: AnalysisView; request_id: string };
  const a = response.data;
  a.binding.exercise_id = exercise;
  a.prepared.binding = { ...a.binding };
  a.profile.exercise_id = exercise;
  a.profile.projection_version = projection.version;
  a.profile.display_edges = [
    [11, 13],
    [12, 14],
  ];
  for (const side of ['reference', 'attempt'] as const) {
    a[side].frames = [10, 20, 30, 40].map((id, i) => ({
      frame_index: id,
      t_ms: i * 100,
      detected: true,
      capture_issue: null,
      landmarks: [11, 13, 12, 14].map((joint) => ({
        id: joint,
        x: 0,
        y: 0,
        z: 0,
        visibility: 1,
        presence: null,
      })),
    }));
    a[(side + '_quality') as 'reference_quality' | 'attempt_quality'] = {
      status: 'ASSESSABLE',
      received_frame_ids: [10, 20, 30, 40],
      valid_mask: [true, true, true, true],
      gap_before_ids: [],
      reason_codes: [],
      config_version: 'test',
    };
  }
  const angles = [10, 20, 30, 40].map((id, i) => ({
    frame_index: id,
    t_ms: i * 100,
    left_deg: i * 10,
    right_deg: i * 12,
    extractor_version: a.feature_version,
  }));
  a.prepared.reference_angles = angles;
  a.prepared.attempt_angles = angles.map((row) => ({ ...row, left_deg: row.left_deg + 2 }));
  a.pause = {
    status: 'MEASURED',
    longest_ms: 100,
    intervals: [{ start_frame_id: 20, end_frame_id: 30, start_ms: 100, end_ms: 200 }],
    reason_codes: [],
    algorithm_version: 'test-pause',
    config_version: 'test-config',
  };
  a.alignment = {
    status: 'AVAILABLE',
    pairs: [
      [10, 10],
      [20, 20],
      [30, 30],
      [40, 40],
    ],
    raw_cost_deg: 8,
    mean_cost_deg: 2,
    reference_gap_before_ids: [],
    attempt_gap_before_ids: [],
    algorithm_version: 'p4-internal-angle-dtw-v1',
    config_version: 'test-config',
    reason_codes: [],
  };
  a.features = [
    { side: 'LEFT', reference_excursion_deg: 90, attempt_excursion_deg: 70 },
    { side: 'RIGHT', reference_excursion_deg: 80, attempt_excursion_deg: 80 },
  ];
  a.priority = 'MEDIUM';
  a.fired_rules = [{ rule_id: 'R1', strength: 0.7, version: 'rules-test' }];
  a.statements = [
    {
      statement_id: 's1',
      source: 'FUZZY_RULE',
      text: 'Review the supplied observation.',
      uncertainty: 'Synthetic test',
      source_refs: [{ kind: 'rule', id: 'R1', field: null, version: 'rules-test', resolved: true }],
    },
  ];
  return response;
}

describe('shared v1 analysis to P4 replay', () => {
  it('binds the authorised session response before loading replay', async () => {
    const response = fixture();
    const session = {
      data: { binding: response.data.binding, status: 'SAVED', created_at: '2026-12-17T12:00:00Z' },
      request_id: null,
    };
    const loaders = { session: vi.fn(async () => session), replay: vi.fn(async () => response) };
    const provider = createSharedReplayProvider(loaders, projection);
    const signal = new AbortController().signal;
    const result = await provider(response.data.binding.session_id, signal);
    expect(loaders.replay).toHaveBeenCalledWith(response.data.binding.session_id, signal);
    expect(result).toMatchObject({ sessionId: response.data.binding.session_id, view: { status: 'ready' } });
    loaders.session.mockResolvedValueOnce({ ...session, data: { ...session.data, status: 'UNASSESSABLE' } });
    await expect(provider(response.data.binding.session_id, signal)).rejects.toMatchObject({
      kind: 'analysis_unavailable',
    });
    await expect(provider('other-session', signal)).rejects.toMatchObject({ kind: 'malformed' });
    expect(loaders.replay).toHaveBeenCalledTimes(1);
    const cancelled = new AbortController();
    cancelled.abort();
    await expect(provider(response.data.binding.session_id, cancelled.signal)).rejects.toThrow();
    expect(loaders.session).toHaveBeenCalledTimes(3);
  });
  it.each(['FORWARD_ARM_RAISE', 'SHOULDER_ABDUCTION'] as const)(
    'maps %s without changing originals',
    (exercise) => {
      const response = fixture(exercise);
      const before = JSON.stringify(response);
      const result = adaptSharedReplay(response, response.data.binding, projection);
      expect(JSON.stringify(response)).toBe(before);
      expect(validSavedSnapshot(result, result)).toBe(true);
      expect(result.view.status).toBe('ready');
      if (result.view.status !== 'ready') throw new Error('fixture');
      expect(result.view.input.reference.map((f) => [f.frameId, f.tMs])).toEqual([
        [10, 0],
        [20, 100],
        [30, 200],
        [40, 300],
      ]);
      expect(result.view.differences?.[1]).toMatchObject({ signedDegrees: 2, rightSignedDegrees: 0 });
      expect(result.view.evidence.find((entry) => entry.id === 'range_deficit')?.measurement?.value).toBe(20);
      expect(result.view.evidence.find((entry) => entry.id === 'statement-s1')?.refs[0]).toMatchObject({
        resolved: true,
        target: { id: 'R1', field: null, version: 'rules-test' },
      });
    },
  );
  it('rejects unknown versions, mismatched binding, masks, times and projection data', () => {
    const response = fixture();
    const binding = { ...response.data.binding };
    const invalid = [
      {
        ...response,
        data: { ...response.data, reference: { ...response.data.reference, schema_version: '2.0' } },
      },
      {
        ...response,
        data: {
          ...response.data,
          prepared: { ...response.data.prepared, binding: { ...binding, analysis_id: 'other' } },
        },
      },
    ];
    for (const value of invalid) expect(() => adaptSharedReplay(value, binding, projection)).toThrow();
    for (const field of ['session_id', 'analysis_id', 'reference_id', 'exercise_id'] as const) {
      expect(() =>
        adaptSharedReplay(response, { ...binding, [field]: 'other' } as Binding, projection),
      ).toThrow();
    }
    expect(() => adaptSharedReplay(response, { ...binding, reference_revision: 2 }, projection)).toThrow();
    response.data.reference_quality.received_frame_ids[1] = 99;
    expect(() => adaptSharedReplay(response, binding, projection)).toThrow();
    const timed = fixture();
    timed.data.attempt.frames[1].t_ms = 0;
    expect(() => adaptSharedReplay(timed, timed.data.binding, projection)).toThrow();
    const badProjection = { ...projection, project: () => [{ id: 99, x: 2, y: 2, usable: true }] };
    expect(() => adaptSharedReplay(fixture(), binding, badProjection)).toThrow();
  });
  it('keeps missing observations, partial coverage and unavailable measurements explicit', () => {
    const response = fixture();
    const a = response.data;
    a.attempt.frames[1] = { ...a.attempt.frames[1], detected: false, landmarks: [] };
    a.attempt_quality.valid_mask[1] = false;
    a.attempt_quality.gap_before_ids = [30];
    a.alignment = {
      ...a.alignment,
      status: 'PARTIAL',
      pairs: [
        [10, 10],
        [30, 30],
        [40, 40],
      ],
      attempt_gap_before_ids: [30],
    };
    a.pause = { ...a.pause, status: 'UNAVAILABLE', longest_ms: null, intervals: [], reason_codes: ['GAP'] };
    a.priority = null;
    a.prepared.attempt_angles[1] = { ...a.prepared.attempt_angles[1], left_deg: null, right_deg: null };
    const result = adaptSharedReplay(response, a.binding, projection);
    expect(validSavedSnapshot(result, result)).toBe(true);
    if (result.view.status !== 'incomplete') throw new Error('fixture');
    expect(result.view.input.attempt[1]).toMatchObject({ frameId: 20, usable: false, points: [] });
    expect(result.view.input.attempt[2].continuousFromPrevious).toBe(false);
    expect(result.view.input.pause.durationMs).toBeNull();
    expect(result.view.alignment?.coverage).toBe('PARTIAL');
    expect(result.view.analysisProvenance?.attempt).toMatchObject({
      frameIds: [10, 20, 30, 40],
      validMask: [true, false, true, true],
      gapBeforeIds: [30],
      alignmentGapBeforeIds: [30],
    });
  });
  it('reports missing or mismatched projection and rejected quality without a player', () => {
    const response = fixture();
    expect(adaptSharedReplay(response, response.data.binding).view.status).toBe('unavailable');
    expect(
      adaptSharedReplay(response, response.data.binding, { ...projection, version: 'wrong' }).view.status,
    ).toBe('unavailable');
    const rejected = JSON.parse(exampleText);
    const result = adaptSharedReplay(rejected, rejected.data.binding, projection);
    expect(result.view.status).toBe('rejected');
    expect(validSavedSnapshot(result, result)).toBe(true);
  });
  it('shows only separately authorised, identity-bound review history', () => {
    const response = fixture();
    const binding = response.data.binding;
    const history = {
      data: {
        binding: { ...binding },
        revision: 1,
        original_statements: response.data.statements,
        events: [
          {
            event_id: 'review-1',
            binding: { ...binding },
            revision: 1,
            created_at: '2026-12-17T12:00:00Z',
            action: 'NOTE',
            statement_id: 's1',
            text: 'Supervisor observation',
            reason: 'Review context',
            reviewer_pseudonym: null,
            supersedes_id: null,
          },
        ],
      },
      request_id: null,
    };
    const without = adaptSharedReplay(response, binding, projection);
    const withHistory = adaptSharedReplay(response, binding, projection, history);
    if (without.view.status !== 'ready' || withHistory.view.status !== 'ready') throw new Error('fixture');
    expect(without.view.evidence.some((e) => e.source === 'HUMAN_NOTE')).toBe(false);
    expect(withHistory.view.evidence.find((e) => e.source === 'HUMAN_NOTE')?.text).toBe(
      'Supervisor observation',
    );
    history.data.events[0].binding = { ...binding, session_id: 'other' };
    expect(() => adaptSharedReplay(response, binding, projection, history)).toThrow();
    history.data.events[0].binding = binding;
    history.data.events[0].created_at = '2026-12-17T12:00:00';
    expect(() => adaptSharedReplay(response, binding, projection, history)).toThrow();
  });
  it('keeps original timing when alignment is unavailable or unsupported', () => {
    const response = fixture();
    response.data.alignment.algorithm_version = 'unknown-version';
    const result = adaptSharedReplay(response, response.data.binding, projection);
    expect(result.view.status).toBe('incomplete');
    if (result.view.status !== 'incomplete') throw new Error('fixture');
    expect(result.view.alignment).toBeNull();
    expect(validSavedSnapshot(result, result)).toBe(true);
    render(<ReplayWorkspace selectedSourceKey={result.view.sourceKey} state={result.view} />);
    expect(screen.getByRole('button', { name: 'Play' })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('tab', { name: 'DTW-aligned phase' }));
    expect(screen.getByRole('alert')).toHaveTextContent('Aligned replay unavailable');
  });
  it('reuses original and aligned playback, keyboard tabs and evidence', () => {
    const response = fixture();
    const result = adaptSharedReplay(response, response.data.binding, projection);
    render(<ReplayWorkspace selectedSourceKey={result.view.sourceKey} state={result.view} />);
    expect(screen.getByRole('heading', { name: 'Forward arm raise' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Play' })).toBeInTheDocument();
    const original = screen.getByRole('tab', { name: 'Original timing' });
    fireEvent.keyDown(original, { key: 'ArrowRight' });
    expect(screen.getByRole('tab', { name: 'DTW-aligned phase' })).toHaveAttribute('aria-selected', 'true');
    fireEvent.change(screen.getByLabelText('Anatomical side'), { target: { value: 'right' } });
    expect(screen.getByLabelText('Anatomical side')).toHaveValue('right');
    fireEvent.keyDown(screen.getByRole('tab', { name: 'DTW-aligned phase' }), { key: 'Home' });
    expect(original).toHaveAttribute('aria-selected', 'true');
    fireEvent.click(screen.getByRole('tab', { name: 'Evidence' }));
    expect(screen.getByText('Review the supplied observation.')).toBeInTheDocument();
  });
});
