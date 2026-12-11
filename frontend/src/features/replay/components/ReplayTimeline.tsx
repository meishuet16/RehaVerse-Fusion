import { Pause, Play, RotateCcw } from 'lucide-react';
import { Button } from '../../../shared/components';
import type { PlaybackClock, PlaybackState } from '../lib/playbackClock';
import type { PauseInterval } from '../lib/suppliedPause';

/**
 * Playback controls and scrubber. Owner: P4.
 * Disabled until a session with replay data is loaded.
 */
export function ReplayTimeline({
  controller,
  phase = false,
  pauseIntervals = [],
}: {
  controller?: { clock: PlaybackClock; state: PlaybackState };
  phase?: boolean;
  pauseIntervals?: readonly PauseInterval[];
}) {
  const disabled = !controller || controller.clock.duration === 0;
  const state = controller?.state;
  return (
    <div className="rv-timeline" aria-disabled={disabled}>
      <Button
        variant="secondary"
        iconOnly
        aria-label={state?.playing ? 'Pause' : 'Play'}
        disabled={disabled}
        onClick={() => (state?.playing ? controller?.clock.pause() : controller?.clock.play())}
      >
        {state?.playing ? <Pause /> : <Play />}
      </Button>
      <Button
        variant="ghost"
        iconOnly
        aria-label="Restart"
        disabled={disabled}
        onClick={() => controller?.clock.restart()}
      >
        <RotateCcw />
      </Button>
      <label className="rv-timeline__scrubber">
        <span className="rv-visually-hidden">{phase ? 'Phase position' : 'Playback position'}</span>
        <input
          type="range"
          min={0}
          max={controller?.clock.duration || 1}
          step={1}
          value={state?.position ?? 0}
          aria-valuetext={
            state
              ? phase
                ? `Phase ${((100 * state.position) / (controller?.clock.duration || 1)).toFixed(1)} percent`
                : `${(state.position / 1000).toFixed(3)} seconds`
              : 'Unavailable'
          }
          onChange={(event) => controller?.clock.seek(Number(event.target.value))}
          disabled={disabled}
        />
        {!phase && (
          <span className="rv-timeline__markers" aria-hidden="true">
            {pauseIntervals.map((interval) => (
              <span
                className="rv-timeline__pause-marker"
                key={interval.startMs}
                style={{
                  left: `${(100 * interval.startMs) / (controller?.clock.duration || 1)}%`,
                  width: `${(100 * (interval.endMs - interval.startMs)) / (controller?.clock.duration || 1)}%`,
                }}
              />
            ))}
          </span>
        )}
      </label>
      <span className="rv-timeline__time" aria-label="Elapsed time">
        {state
          ? phase
            ? `Phase ${((100 * state.position) / (controller?.clock.duration || 1)).toFixed(1)}%`
            : `${(state.position / 1000).toFixed(3)} s`
          : '--:--'}
      </span>
      <label>
        Speed{' '}
        <select
          aria-label="Playback speed"
          disabled={disabled}
          value={state?.speed ?? 1}
          onChange={(event) => controller?.clock.setSpeed(Number(event.target.value))}
        >
          {[0.5, 1, 1.5, 2].map((speed) => (
            <option key={speed} value={speed}>
              {speed}×
            </option>
          ))}
        </select>
      </label>
    </div>
  );
}
