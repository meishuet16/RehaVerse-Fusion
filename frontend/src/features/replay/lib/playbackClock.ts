export interface Scheduler {
  now(): number;
  request(callback: (time: number) => void): number;
  cancel(id: number): void;
}
export interface PlaybackState {
  position: number;
  playing: boolean;
  speed: number;
}
export const browserScheduler: Scheduler = {
  now: () => performance.now(),
  request: (fn) => requestAnimationFrame(fn),
  cancel: (id) => cancelAnimationFrame(id),
};

/** One cancellable clock, with externally supplied domain duration (ms or phase units). */
export class PlaybackClock {
  private state: PlaybackState = { position: 0, playing: false, speed: 1 };
  private listeners = new Set<() => void>();
  private pending: number | null = null;
  private lastTime = 0;
  readonly duration: number;
  private scheduler: Scheduler;
  constructor(duration: number, scheduler: Scheduler = browserScheduler) {
    if (!Number.isFinite(duration) || duration < 0) throw new Error('Invalid playback duration');
    this.duration = duration;
    this.scheduler = scheduler;
  }
  getSnapshot = () => this.state;
  subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  };
  private update(next: PlaybackState) {
    this.state = next;
    this.listeners.forEach((fn) => fn());
  }
  private cancel() {
    if (this.pending !== null) this.scheduler.cancel(this.pending);
    this.pending = null;
  }
  private schedule() {
    if (this.pending === null && this.state.playing) this.pending = this.scheduler.request(this.tick);
  }
  private advanceTo(time: number) {
    const position = Math.min(
      this.duration,
      this.state.position + Math.max(0, time - this.lastTime) * this.state.speed,
    );
    this.lastTime = time;
    this.update({ ...this.state, position, playing: position < this.duration });
  }
  private tick = (time: number) => {
    this.pending = null;
    this.advanceTo(time);
    this.schedule();
  };
  play = () => {
    if (this.state.playing || this.duration === 0) return;
    this.lastTime = this.scheduler.now();
    this.update({
      ...this.state,
      position: this.state.position >= this.duration ? 0 : this.state.position,
      playing: true,
    });
    this.schedule();
  };
  pause = () => {
    this.cancel();
    if (this.state.playing) this.advanceTo(this.scheduler.now());
    if (this.state.playing) this.update({ ...this.state, playing: false });
  };
  seek = (position: number) => {
    if (!Number.isFinite(position)) throw new Error('Invalid seek');
    const next = Math.max(0, Math.min(this.duration, position));
    this.lastTime = this.scheduler.now();
    this.update({ ...this.state, position: next, playing: this.state.playing && next < this.duration });
    if (!this.state.playing) this.cancel();
  };
  restart = () => {
    this.pause();
    this.seek(0);
  };
  setSpeed = (speed: number) => {
    if (![0.5, 1, 1.5, 2].includes(speed)) throw new Error('Unsupported playback speed');
    if (this.state.playing) this.advanceTo(this.scheduler.now());
    this.lastTime = this.scheduler.now();
    this.update({ ...this.state, speed });
    if (!this.state.playing) this.cancel();
  };
}
