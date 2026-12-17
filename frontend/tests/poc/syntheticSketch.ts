/** TEST HARNESS ONLY. Inverse sketch of known test angles, not camera extraction.
 * Arbitrary drawing IDs/coordinates are NOT a MediaPipe map, P3 geometry or data.
 * Equal sides are explicitly synthetic duplication. Nothing is imported by app src.
 */
import type { DisplayEdge, DisplayFrame } from '../../src/features/replay/lib/displayFrames';
import referenceInput from '../../../fixtures/synthetic/angle_reference_61.json';
import attemptInput from '../../../fixtures/synthetic/angle_paused_106.json';
import dtwOutput from '../../../docs/replay/evidence/P4_PHASE02_DTW_EXPERIMENT.json';
import pauseOutput from '../../../docs/replay/evidence/P4_PHASE03_PAUSE_EXPERIMENT.json';

export const sketchEdges: readonly DisplayEdge[] = [
  [0, 1],
  [0, 2],
  [2, 4],
  [1, 3],
  [3, 5],
  [0, 6],
  [1, 7],
  [6, 7],
  [6, 8],
  [7, 9],
  [10, 11],
  [11, 0],
  [11, 1],
];

function sketch(angle: number, tMs: number, frameId: number): DisplayFrame {
  const radians = (angle * Math.PI) / 180;
  const arm = (id: number, side: number, length: number) => ({
    id,
    x: (side < 0 ? 32 : 68) + side * length * Math.sin(radians),
    y: 28 + length * Math.cos(radians),
    usable: true,
  });
  return {
    frameId,
    tMs,
    usable: true,
    continuousFromPrevious: true,
    points: [
      { id: 0, x: 32, y: 28, usable: true },
      { id: 1, x: 68, y: 28, usable: true },
      arm(2, -1, 16),
      arm(3, 1, 16),
      arm(4, -1, 30),
      arm(5, 1, 30),
      { id: 6, x: 42, y: 64, usable: true },
      { id: 7, x: 58, y: 64, usable: true },
      { id: 8, x: 40, y: 87, usable: true },
      { id: 9, x: 60, y: 87, usable: true },
      { id: 10, x: 50, y: 10, usable: true },
      { id: 11, x: 50, y: 22, usable: true },
    ],
  };
}

export function syntheticComparison() {
  return {
    reference: referenceInput.angles_deg.map((angle, i) => sketch(angle, referenceInput.t_ms[i], i)),
    attempt: attemptInput.angles_deg.map((angle, i) => sketch(angle, attemptInput.t_ms[i], i)),
    edges: sketchEdges,
    provenance: 'SYNTHETIC' as const,
    pause: {
      durationMs: pauseOutput.paused_attempt.duration_ms,
      version: pauseOutput.paused_attempt.algorithm_version,
      intervals: pauseOutput.paused_attempt.intervals.map((interval) => ({
        startMs: interval.start_ms,
        endMs: interval.end_ms,
      })),
    },
  };
}

export const computedAlignment = {
  algorithmVersion: dtwOutput.algorithm_version,
  pairs: dtwOutput.path.map(([ref, att]) => [ref, att] as const),
};

/** Test-only arithmetic from known supplied angle channels, never from drawing points. */
export function syntheticDifferences() {
  const refs = new Map(
    referenceInput.angles_deg.map((angle, i) => [i, { angle, tMs: referenceInput.t_ms[i] }]),
  );
  const attempts = new Map(
    attemptInput.angles_deg.map((angle, i) => [i, { angle, tMs: attemptInput.t_ms[i] }]),
  );
  return computedAlignment.pairs.map(([referenceId, attemptId]) => ({
    referenceId,
    attemptId,
    referenceMs: refs.get(referenceId)!.tMs,
    attemptMs: attempts.get(attemptId)!.tMs,
    signedDegrees: attempts.get(attemptId)!.angle - refs.get(referenceId)!.angle,
  }));
}
