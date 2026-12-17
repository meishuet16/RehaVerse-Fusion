import { act, fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { PlaybackClock } from '../src/features/replay/lib/playbackClock';
import { originalFrameAt, validateSeries } from '../src/features/replay/lib/originalTimeline';
import { OriginalReplayPlayer } from '../src/features/replay/components/OriginalReplayPlayer';
import { useReplayClock } from '../src/features/replay/hooks/useReplayClock';
import type { DisplayFrame } from '../src/features/replay/lib/displayFrames';

function frame(frameId: number, tMs: number): DisplayFrame {
  return {
    frameId,
    tMs,
    usable: true,
    continuousFromPrevious: true,
    points: [{ id: 1, x: 50, y: 50, usable: true }],
  };
}
function scheduler() {
  let time = 0,
    id = 0;
  const pending = new Map<number, (t: number) => void>();
  return {
    now: () => time,
    request: (fn: (t: number) => void) => {
      pending.set(++id, fn);
      return id;
    },
    cancel: (key: number) => {
      pending.delete(key);
    },
    pending,
    elapseWithoutFrame: (ms: number) => {
      time += ms;
    },
    advance: (ms: number) => {
      time += ms;
      const callbacks = [...pending.values()];
      pending.clear();
      callbacks.forEach((fn) => fn(time));
    },
  };
}

describe('original-time selection', () => {
  it('keeps initial gap, explicit missing spans, sparse IDs and shorter end honest', () => {
    const seq = [frame(10, 100), frame(40, 200), { ...frame(90, 300), usable: false }, frame(100, 400)];
    validateSeries(seq);
    expect(originalFrameAt(seq, 0).frame).toBeNull();
    expect(originalFrameAt(seq, 150).frame?.frameId).toBe(10);
    expect(originalFrameAt(seq, 250).frame).toBeNull();
    expect(originalFrameAt(seq, 300).frame).toBeNull();
    expect(originalFrameAt(seq, 350).frame).toBeNull();
    expect(originalFrameAt(seq, 1000)).toEqual({ frame: seq[3], finished: true });
    expect(originalFrameAt([frame(0, 0), frame(1, 1000)], 400).frame).toBeNull();
    expect(
      originalFrameAt([frame(0, 0), { ...frame(1, 200), continuousFromPrevious: false }], 100).frame,
    ).toBeNull();
  });
  it('rejects invalid times and nonmonotonic inputs', () => {
    expect(() => validateSeries([frame(0, 0), frame(10, 0)])).toThrow();
    expect(() => originalFrameAt([], NaN)).toThrow();
    expect(originalFrameAt([], 0).frame).toBeNull();
  });
});

describe('single playback clock', () => {
  it('does not lose elapsed time when speed or pause changes between frames', () => {
    const schedule = scheduler();
    const clock = new PlaybackClock(2000, schedule);
    clock.play();
    schedule.elapseWithoutFrame(80);
    clock.setSpeed(2);
    expect(clock.getSnapshot().position).toBe(80);
    schedule.elapseWithoutFrame(40);
    clock.pause();
    expect(clock.getSnapshot().position).toBe(160);
    expect(schedule.pending.size).toBe(0);
  });
  it('supports seek, pause, speed, end clamp and restart without duplicate scheduling', () => {
    const schedule = scheduler();
    const clock = new PlaybackClock(3500, schedule);
    clock.play();
    clock.play();
    expect(schedule.pending.size).toBe(1);
    schedule.advance(500);
    expect(clock.getSnapshot().position).toBe(500);
    clock.setSpeed(2);
    schedule.advance(250);
    expect(clock.getSnapshot().position).toBe(1000);
    clock.seek(2000);
    schedule.advance(250);
    expect(clock.getSnapshot().position).toBe(2500);
    clock.pause();
    expect(schedule.pending.size).toBe(0);
    schedule.advance(300);
    expect(clock.getSnapshot().position).toBe(2500);
    clock.play();
    schedule.advance(1000);
    expect(clock.getSnapshot()).toEqual({ position: 3500, playing: false, speed: 2 });
    expect(schedule.pending.size).toBe(0);
    clock.restart();
    expect(clock.getSnapshot().position).toBe(0);
    expect(() => clock.seek(NaN)).toThrow();
    expect(() => clock.setSpeed(10)).toThrow();
  });
  it('cancels clock on unmount and resets immediately on a new source', () => {
    const schedule = scheduler();
    let active: PlaybackClock;
    function Harness({ source }: { source: object }) {
      const { clock, state } = useReplayClock(3500, source, schedule);
      active = clock;
      return <p>{state.position}</p>;
    }
    const view = render(<Harness source={{}} />);
    act(() => {
      active.play();
      schedule.advance(100);
    });
    expect(schedule.pending.size).toBe(1);
    view.rerender(<Harness source={{}} />);
    expect(screen.getByText('0')).toBeInTheDocument();
    expect(schedule.pending.size).toBe(0);
    act(() => active.play());
    view.unmount();
    expect(schedule.pending.size).toBe(0);
  });
  it('wires accessible controls and distinguishes unavailable pause from zero', () => {
    const reference = [frame(0, 0), frame(1, 2000)];
    const attempt = [frame(5, 0), frame(10, 3500)];
    render(
      <OriginalReplayPlayer
        reference={reference}
        attempt={attempt}
        edges={[]}
        provenance="SYNTHETIC"
        pause={{ durationMs: null, reason: 'missing data', version: 'test' }}
      />,
    );
    fireEvent.change(screen.getByRole('slider', { name: 'Playback position' }), {
      target: { value: '2200' },
    });
    expect(screen.getByText(/Reference duration: 2.000 s \(Finished\)/)).toBeInTheDocument();
    expect(screen.getByText(/Unavailable \(missing data\)/)).toBeInTheDocument();
    fireEvent.change(screen.getByRole('combobox', { name: 'Playback speed' }), { target: { value: '0.5' } });
    fireEvent.click(screen.getByRole('button', { name: 'Restart' }));
    expect(screen.getByRole('slider')).toHaveValue('0');
  });
});
