import { useEffect, useState } from 'react';
import { cx } from '../../../shared/utils/cx';

interface RecordControlProps {
  /** True once exercise, approved reference and privacy notice are all done. */
  ready: boolean;
  /** What is still missing, shown while not ready. */
  missing: string[];
}

function clock(totalSeconds: number) {
  const minutes = String(Math.floor(totalSeconds / 60)).padStart(2, '0');
  const seconds = String(totalSeconds % 60).padStart(2, '0');
  return `${minutes}:${seconds}`;
}

/**
 * Round record button with a timer. UI PREVIEW ONLY: it does not capture frames or start an
 * analysis yet. The capture controller (P1-03) will replace the local state below, and must keep
 * the camera stream owned by CameraStage so it is released on cancel, error and navigation.
 */
export function RecordControl({ ready, missing }: RecordControlProps) {
  const [recording, setRecording] = useState(false);
  const [seconds, setSeconds] = useState(0);
  const [stopped, setStopped] = useState(false);

  useEffect(() => {
    if (!recording) return;
    const timer = window.setInterval(() => setSeconds((value) => value + 1), 1000);
    return () => window.clearInterval(timer);
  }, [recording]);

  const toggle = () => {
    if (!recording) setSeconds(0);
    else setStopped(true);
    setRecording(!recording);
  };

  const status = recording
    ? 'Preview timer running. Nothing is captured yet.'
    : !ready
      ? `Still needed: ${missing.join(', ')}.`
      : stopped
        ? 'Preview stopped. No movement was captured.'
        : 'Ready. Press to start the preview timer.';

  return (
    <div className="rv-record">
      <p className="rv-record__preview" role="note">
        UI preview only. Recording is not connected yet, so no frames are captured and no analysis runs.
      </p>
      <button
        type="button"
        className={cx('rv-record__button', recording && 'rv-record__button--on')}
        disabled={!ready}
        aria-label={recording ? 'Stop recording preview' : 'Start recording preview'}
        aria-describedby="record-status"
        onClick={toggle}
      >
        <span className="rv-record__dot" aria-hidden="true" />
      </button>
      <p className="rv-record__timer" aria-hidden="true">
        {clock(seconds)}
      </p>
      <p id="record-status" className="rv-record__status" aria-live="polite">
        {status}
      </p>
    </div>
  );
}
