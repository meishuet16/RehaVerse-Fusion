import { act, renderHook } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { MAX_RECORDING_MS } from '../src/features/capture/lib/recordingFrames';
import { useFrameRecorder } from '../src/features/capture/useFrameRecorder';
import type { PoseFrame } from '../src/shared/types/contracts';

const frame = (index: number, t_ms: number): PoseFrame => ({
  frame_index: index,
  t_ms,
  detected: true,
  landmarks: [],
  capture_issue: null,
});

function record(times: number[], offset = 0) {
  const autoStop = vi.fn();
  const hook = renderHook(() => useFrameRecorder());
  act(() => hook.result.current.start(autoStop));
  times.forEach((t, i) => act(() => hook.result.current.onPoseFrame(frame(100 + i, offset + t))));
  return { hook, autoStop };
}

describe('useFrameRecorder time limit', () => {
  it('matches the server limit of 20 s', () => {
    expect(MAX_RECORDING_MS).toBe(20_000);
  });

  it('keeps a frame at exactly 20,000 ms and stops there', () => {
    const { hook, autoStop } = record([0, 10_000, 20_000], 5_000);
    expect(hook.result.current.status).toBe('stopped');
    expect(autoStop).toHaveBeenCalledTimes(1);
    expect(autoStop.mock.calls[0][0].map((f: PoseFrame) => f.t_ms)).toEqual([0, 10_000, 20_000]);
  });

  it('drops the frame that jumps from just below to just above the limit and keeps timestamps', () => {
    const { autoStop } = record([0, 33, 19_999, 20_001]);
    expect(autoStop).toHaveBeenCalledTimes(1);
    const sent = autoStop.mock.calls[0][0] as PoseFrame[];
    expect(sent.map((f) => f.t_ms)).toEqual([0, 33, 19_999]);
    expect(sent.map((f) => f.frame_index)).toEqual([0, 1, 2]);
  });

  it('ignores frames after the recording has ended', () => {
    const { hook, autoStop } = record([0, 20_001]);
    act(() => hook.result.current.onPoseFrame(frame(500, 30_000)));
    expect(autoStop).toHaveBeenCalledTimes(1);
  });

  it('never calls a stale auto-stop after discard', () => {
    const { hook, autoStop } = record([0, 100]);
    act(() => hook.result.current.discard());
    act(() => hook.result.current.onPoseFrame(frame(9, 20_000)));
    expect(autoStop).not.toHaveBeenCalled();
    expect(hook.result.current.status).toBe('idle');
  });
});
