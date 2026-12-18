import { cx } from '../../../shared/utils/cx';

interface RecordControlProps {
  /** True once exercise, approved reference and privacy notice are all done. */
  ready: boolean;
  /** What is still missing, shown while not ready. */
  missing: string[];
  recording: boolean;
  seconds: number;
  /** Disables the button for a reason that is not "missing" (busy, camera off). Shown as status. */
  blockedReason: string | null;
  onStart: () => void;
  onStop: () => void;
}

function clock(totalSeconds: number) {
  const minutes = String(Math.floor(totalSeconds / 60)).padStart(2, '0');
  const seconds = String(totalSeconds % 60).padStart(2, '0');
  return `${minutes}:${seconds}`;
}

/**
 * Round record button with a timer. The camera stream stays owned by CameraStage; this only starts
 * and stops collecting the frames it produces.
 */
export function RecordControl({
  ready,
  missing,
  recording,
  seconds,
  blockedReason,
  onStart,
  onStop,
}: RecordControlProps) {
  const enabled = ready && (recording || blockedReason === null);
  const status = recording
    ? 'Recording. Do the movement slowly, then press stop.'
    : !ready
      ? `Still needed: ${missing.join(', ')}.`
      : (blockedReason ?? 'Ready. Press to start recording.');

  return (
    <div className="rv-record">
      <button
        type="button"
        className={cx('rv-record__button', recording && 'rv-record__button--on')}
        disabled={!enabled}
        aria-label={recording ? 'Stop recording' : 'Start recording'}
        aria-describedby="record-status"
        onClick={recording ? onStop : onStart}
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
