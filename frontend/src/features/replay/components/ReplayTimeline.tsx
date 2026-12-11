import { Play, RotateCcw } from 'lucide-react';
import { Button } from '../../../shared/components';

/**
 * Playback controls and scrubber. Owner: P4.
 * Disabled until a session with replay data is loaded.
 */
export function ReplayTimeline({ disabled = true }: { disabled?: boolean }) {
  return (
    <div className="rv-timeline" aria-disabled={disabled}>
      <Button variant="secondary" iconOnly aria-label="Play" disabled={disabled}>
        <Play />
      </Button>
      <Button variant="ghost" iconOnly aria-label="Restart" disabled={disabled}>
        <RotateCcw />
      </Button>
      <label className="rv-timeline__scrubber">
        <span className="rv-visually-hidden">Playback position</span>
        <input type="range" min={0} max={100} defaultValue={0} disabled={disabled} />
      </label>
      <span className="rv-timeline__time" aria-label="Elapsed time">
        --:--
      </span>
    </div>
  );
}
