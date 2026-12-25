import { useCallback, useRef, useState } from 'react';
import type { PoseFrame } from '../../shared/types/contracts';
import { MAX_RECORDING_MS, rebaseRecording } from './lib/recordingFrames';

export type RecorderStatus = 'idle' | 'recording' | 'stopped';

/**
 * Collects the pose frames CameraStage produces between start and stop. Frames stay in memory on
 * this device; nothing is stored or sent until the caller submits them.
 */
export function useFrameRecorder() {
  const [status, setStatus] = useState<RecorderStatus>('idle');
  const [seconds, setSeconds] = useState(0);
  const buffer = useRef<PoseFrame[]>([]);
  const active = useRef(false);
  const finished = useRef<PoseFrame[]>([]);
  const onAutoStop = useRef<((frames: PoseFrame[]) => void) | null>(null);

  const finish = useCallback(() => {
    active.current = false;
    onAutoStop.current = null;
    finished.current = rebaseRecording(buffer.current);
    buffer.current = [];
    setStatus('stopped');
    return finished.current;
  }, []);

  /** Ends the recording at the time limit and hands the retained frames to the auto-stop callback once. */
  const stopAtLimit = useCallback(() => {
    const callback = onAutoStop.current;
    const frames = finish();
    callback?.(frames);
  }, [finish]);

  /** Pass to CameraStage as `onPoseFrame`. Ignored unless a recording is running. */
  const onPoseFrame = useCallback(
    (frame: PoseFrame) => {
      if (!active.current) return;
      const first = buffer.current[0];
      const elapsed = first ? frame.t_ms - first.t_ms : 0;
      // A frame past the limit is not kept: the server rejects the whole attempt over 20 s.
      if (elapsed > MAX_RECORDING_MS) {
        stopAtLimit();
        return;
      }
      buffer.current.push(frame);
      const wholeSeconds = Math.floor(elapsed / 1000);
      setSeconds((previous) => (previous === wholeSeconds ? previous : wholeSeconds));
      if (elapsed >= MAX_RECORDING_MS) stopAtLimit();
    },
    [stopAtLimit],
  );

  /** `autoStop` runs with the frames if the time limit ends the recording. */
  const start = useCallback((autoStop?: (frames: PoseFrame[]) => void) => {
    buffer.current = [];
    finished.current = [];
    onAutoStop.current = autoStop ?? null;
    active.current = true;
    setSeconds(0);
    setStatus('recording');
  }, []);

  const stop = useCallback(() => (active.current ? finish() : finished.current), [finish]);

  /** Throws the recording away (camera lost, retake). */
  const discard = useCallback(() => {
    active.current = false;
    onAutoStop.current = null;
    buffer.current = [];
    finished.current = [];
    setSeconds(0);
    setStatus('idle');
  }, []);

  return { status, seconds, onPoseFrame, start, stop, discard };
}
