import exampleText from '../../../contracts/shared/v1/examples/replay-unavailable.json?raw';
import type { AnalysisView, Binding } from '../../../contracts/shared/v1/shared';
import type { DisplayProjection } from '../../src/features/replay/lib/sharedAnalysisAdapter';

// Isolated synthetic display fixture. The points are predeclared screen values.
// Wire source labels simulate an approved server response only in tests.
export const projection: DisplayProjection = {
  version: 'test-display-v1',
  project: (frame) =>
    frame.landmarks.map((p, i) => ({
      id: p.id,
      x: 20 + i * 15,
      y: 40,
      usable: true,
    })),
};
export function fixture(exercise: Binding['exercise_id'] = 'FORWARD_ARM_RAISE') {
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
    a[side].source = 'APPROVED_RECORDING';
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
