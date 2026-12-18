import { describe, expect, it } from 'vitest';
import {
  AttemptTooLongError,
  MAX_ATTEMPT_FRAMES,
  REQUIRED_LANDMARK_IDS,
  buildAttemptSequence,
} from '../src/features/capture/lib/attemptSequence';
import type { PoseFrame } from '../src/shared/types/contracts';

const versions = { pipeline_version: 'p1', framing_revision: 'f1', coordinate_version: 'c1' };

function detected(index: number, ids: number[] = Array.from({ length: 33 }, (_, i) => i)): PoseFrame {
  return {
    frame_index: index,
    t_ms: index * 33,
    detected: true,
    capture_issue: null,
    landmarks: ids.map((id) => ({ id, x: id / 100, y: 0.1, z: 0.2, visibility: 0.9, presence: 0.8 })),
  };
}

describe('buildAttemptSequence', () => {
  it('keeps only the eight required joints and copies the reference versions', () => {
    const sequence = buildAttemptSequence([detected(0)], versions);
    expect(sequence).toMatchObject({
      schema_version: '1.0',
      source: 'CAMERA',
      coordinate_space: 'WORLD_M',
      ...versions,
    });
    expect(sequence.frames[0].landmarks.map((p) => p.id)).toEqual([...REQUIRED_LANDMARK_IDS]);
  });

  it('keeps frames where no pose was found, without landmarks, so the gate counts them', () => {
    const missing: PoseFrame = {
      frame_index: 1,
      t_ms: 33,
      detected: false,
      capture_issue: 'POSE_NOT_DETECTED',
      landmarks: [{ id: 11, x: 0, y: 0, z: 0, visibility: 1 }],
    };
    const sequence = buildAttemptSequence([detected(0), missing, detected(2)], versions);
    expect(sequence.frames.map((f) => f.frame_index)).toEqual([0, 1, 2]);
    expect(sequence.frames[1]).toMatchObject({
      detected: false,
      landmarks: [],
      capture_issue: 'POSE_NOT_DETECTED',
    });
  });

  it('orders frames and drops a repeated index', () => {
    const sequence = buildAttemptSequence([detected(2), detected(0), detected(0), detected(1)], versions);
    expect(sequence.frames.map((f) => f.frame_index)).toEqual([0, 1, 2]);
  });

  it('fills a missing presence value with null', () => {
    const frame = detected(0, [11]);
    delete frame.landmarks[0].presence;
    expect(buildAttemptSequence([frame], versions).frames[0].landmarks[0].presence).toBeNull();
  });

  it('refuses a recording longer than the server accepts', () => {
    const frames = Array.from({ length: MAX_ATTEMPT_FRAMES + 1 }, (_, i) => detected(i, [11]));
    expect(() => buildAttemptSequence(frames, versions)).toThrow(AttemptTooLongError);
  });

  it('stays within the 2 MiB request limit for a 20 second capture at 30 fps', () => {
    const frames = Array.from({ length: 600 }, (_, i) => detected(i));
    const bytes = new TextEncoder().encode(JSON.stringify(buildAttemptSequence(frames, versions))).length;
    expect(bytes).toBeLessThan(2 * 1024 * 1024);
  });
});
