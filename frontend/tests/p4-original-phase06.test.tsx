import { act, fireEvent, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { OriginalReplayPlayer } from '../src/features/replay/components/OriginalReplayPlayer';
import { originalFrameAt, validateSeries } from '../src/features/replay/lib/originalTimeline';
import { PlaybackClock } from '../src/features/replay/lib/playbackClock';
import { suppliedPauseView } from '../src/features/replay/lib/suppliedPause';
import type { SuppliedPause } from '../src/features/replay/lib/suppliedPause';
import type { OriginalReplayProps } from '../src/features/replay/components/OriginalReplayPlayer';
import type { DisplayFrame } from '../src/features/replay/lib/displayFrames';
import { syntheticComparison } from './poc/syntheticSketch';

function frame(frameId: number, tMs: number, usable = true): DisplayFrame {
  return { frameId, tMs, usable, continuousFromPrevious: true, points: [] };
}
function fakeScheduler() {
  let time = 0,
    id = 0;
  const pending = new Map<number, (t: number) => void>();
  return {
    pending,
    now: () => time,
    request: (fn: (t: number) => void) => {
      pending.set(++id, fn);
      return id;
    },
    cancel: (key: number) => {
      pending.delete(key);
    },
    advance: (ms: number) => {
      time += ms;
      const callbacks = [...pending.values()];
      pending.clear();
      callbacks.forEach((fn) => fn(time));
    },
  };
}

describe('Phase 06 original capture timeline boundaries', () => {
  it('preserves sparse IDs, observation boundaries and caller policy without changing arrays', () => {
    const source = Object.freeze([frame(8, 100), frame(42, 350), frame(200, 601)]);
    const before = JSON.stringify(source);
    validateSeries(source);
    expect(originalFrameAt(source, 99).frame).toBeNull();
    expect(originalFrameAt(source, 100).frame?.frameId).toBe(8);
    expect(originalFrameAt(source, 225).frame?.frameId).toBe(8);
    expect(originalFrameAt(source, 226).frame?.frameId).toBe(42);
    expect(originalFrameAt(source, 350).frame?.frameId).toBe(42);
    expect(originalFrameAt(source, 400).frame).toBeNull(); // 251 ms exceeds internal default
    expect(originalFrameAt(source, 400, 300).frame?.frameId).toBe(42);
    expect(JSON.stringify(source)).toBe(before);
  });
  it('handles empty, one frame, exact missing endpoints and unusable final sample honestly', () => {
    expect(originalFrameAt([], 0)).toEqual({ frame: null, finished: false });
    const one = [frame(9, 500)];
    expect(originalFrameAt(one, 499).frame).toBeNull();
    expect(originalFrameAt(one, 500)).toEqual({ frame: one[0], finished: true });
    const missing = [frame(1, 0), frame(4, 100, false), frame(8, 200)];
    for (const time of [1, 99, 100, 101, 199]) expect(originalFrameAt(missing, time).frame).toBeNull();
    expect(originalFrameAt(missing, 200).frame?.frameId).toBe(8);
    expect(originalFrameAt([frame(0, 0), frame(1, 100, false)], 500)).toEqual({
      frame: null,
      finished: true,
    });
  });
  it.each([[frame(2, 10), frame(1, 20)], [frame(1, 0), frame(2, NaN)], [frame(1, -1)]])(
    'rejects invalid received sequences: %j',
    (...frames) => {
      expect(() => validateSeries(frames)).toThrow();
    },
  );
});

describe('supplied backend pause display validation', () => {
  const measured: SuppliedPause = {
    durationMs: 1500,
    version: 'backend-v2',
    intervals: [{ startMs: 500, endMs: 2000 }],
  };
  it('preserves measured endpoints; unavailable diagnostics never become markers', () => {
    expect(suppliedPauseView(measured, 3500).intervals).toBe(measured.intervals);
    expect(suppliedPauseView({ ...measured, durationMs: null, reason: 'gap' }, 3500)).toEqual({
      durationMs: null,
      reason: 'gap',
      intervals: [],
    });
    expect(suppliedPauseView({ durationMs: 0, version: 'v2', intervals: [] }, 3500).durationMs).toBe(0);
  });
  it.each([
    { ...measured, durationMs: NaN },
    { ...measured, durationMs: -1 },
    { ...measured, durationMs: 4000, intervals: [] },
    { ...measured, durationMs: 0 },
    { ...measured, version: '' },
    { ...measured, intervals: [{ startMs: 500, endMs: Infinity }] },
    { ...measured, intervals: [{ startMs: 2000, endMs: 500 }] },
    { ...measured, intervals: [{ startMs: -1, endMs: 1499 }] },
    { ...measured, intervals: [{ startMs: 2500, endMs: 4000 }] },
    {
      ...measured,
      intervals: [
        { startMs: 500, endMs: 2000 },
        { startMs: 1000, endMs: 2500 },
      ],
    },
  ])('withholds malformed result %j', (pause) => {
    expect(suppliedPauseView(pause, 3500).durationMs).toBeNull();
    expect(suppliedPauseView(pause, 3500).intervals).toEqual([]);
  });
});

describe('fixture-driven original player and one scheduler', () => {
  it('shows supplied pause interval before/at/after the hold; never stretches shorter recording', () => {
    const input = syntheticComparison();
    const original = JSON.stringify(input);
    const { container } = render(<OriginalReplayPlayer {...input} />);
    const seek = (ms: number) =>
      fireEvent.change(screen.getByRole('slider'), { target: { value: String(ms) } });
    seek(499);
    expect(screen.getByText('Outside supplied pause intervals')).toBeInTheDocument();
    seek(500);
    expect(screen.getByText('Within supplied pause interval')).toBeInTheDocument();
    seek(1999);
    expect(screen.getByText('Within supplied pause interval')).toBeInTheDocument();
    seek(2000);
    expect(screen.getByText('Outside supplied pause intervals')).toBeInTheDocument();
    seek(2200);
    expect(screen.getByText('Original time: 2.000 s')).toBeInTheDocument();
    expect(screen.getByText(/Reference duration: 2.000 s \(Finished\)/)).toBeInTheDocument();
    expect(screen.getByText('0.500–2.000 s')).toBeInTheDocument();
    expect(container.querySelector('.rv-timeline__pause-marker')).toHaveStyle({
      left: `${(100 * 500) / 3500}%`,
      width: `${(100 * 1500) / 3500}%`,
    });
    expect(screen.getByRole('slider')).toHaveAttribute('aria-valuetext', '2.200 seconds');
    expect(JSON.stringify(input)).toBe(original);
  });
  it('wires focusable seek, play/pause, speed, restart and source cleanup through actual player', async () => {
    const schedule = fakeScheduler();
    const input = syntheticComparison();
    const view = render(<OriginalReplayPlayer {...input} sourceKey="first" scheduler={schedule} />);
    await userEvent.click(screen.getByRole('button', { name: 'Play' }));
    act(() => schedule.advance(500));
    expect(screen.getByRole('slider')).toHaveValue('500');
    fireEvent.change(screen.getByRole('slider'), { target: { value: '1000' } });
    fireEvent.change(screen.getByRole('combobox'), { target: { value: '2' } });
    act(() => schedule.advance(250));
    expect(screen.getByRole('slider')).toHaveValue('1500');
    expect(schedule.pending.size).toBe(1);
    await userEvent.click(screen.getByRole('button', { name: 'Pause' }));
    expect(schedule.pending.size).toBe(0);
    // jsdom/user-event cannot emulate native range Home defaults. Check focus/change
    // here; actual native keyboard behaviour must be checked in the browser.
    screen.getByRole('slider').focus();
    fireEvent.change(screen.getByRole('slider'), { target: { value: '0' } });
    expect(screen.getByRole('slider')).toHaveFocus();
    await userEvent.click(screen.getByRole('button', { name: 'Play' }));
    act(() => schedule.advance(100));
    view.rerender(<OriginalReplayPlayer {...input} sourceKey="second" scheduler={schedule} />);
    expect(screen.getByRole('slider')).toHaveValue('0');
    expect(schedule.pending.size).toBe(0);
    await userEvent.click(screen.getByRole('button', { name: 'Play' }));
    act(() => schedule.advance(4000));
    expect(screen.getByRole('slider')).toHaveValue('3500');
    expect(screen.getByRole('button', { name: 'Play' })).toBeInTheDocument();
    expect(schedule.pending.size).toBe(0);
    await userEvent.click(screen.getByRole('button', { name: 'Restart' }));
    expect(screen.getByRole('slider')).toHaveValue('0');
    await userEvent.click(screen.getByRole('button', { name: 'Play' }));
    view.unmount();
    expect(schedule.pending.size).toBe(0);
  });
  it('distinguishes valid zero, missing intervals, unavailable result, invalid input and empty/one-frame data', () => {
    const input: OriginalReplayProps = { ...syntheticComparison(), pause: { durationMs: 0, version: 'v2' } };
    const view = render(<OriginalReplayPlayer {...input} />);
    expect(screen.getByText(/No qualifying interior pause/)).toBeInTheDocument();
    view.rerender(<OriginalReplayPlayer {...input} pause={{ durationMs: 1500, version: 'v2' }} />);
    expect(screen.getByText(/duration supplied without endpoints/)).toBeInTheDocument();
    view.rerender(
      <OriginalReplayPlayer {...input} pause={{ durationMs: null, reason: 'gap', version: 'v2' }} />,
    );
    expect(screen.getByText(/Unavailable \(gap\)/)).toBeInTheDocument();
    view.rerender(<OriginalReplayPlayer {...input} reference={[frame(1, NaN)]} />);
    expect(screen.getByRole('alert')).toHaveTextContent('invalid frame sequence');
    view.rerender(<OriginalReplayPlayer {...input} reference={[]} attempt={[]} />);
    expect(screen.getByRole('button', { name: 'Play' })).toBeDisabled();
    view.rerender(<OriginalReplayPlayer {...input} reference={[frame(50, 0)]} attempt={[frame(90, 0)]} />);
    expect(screen.getByText(/Attempt duration: 0.000 s \(Finished\)/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Play' })).toBeDisabled();
  });
  it('handles zero-duration clocks, all allowed speeds, paused seek and restart while playing', () => {
    const schedule = fakeScheduler();
    const empty = new PlaybackClock(0, schedule);
    empty.play();
    expect(schedule.pending.size).toBe(0);
    for (const speed of [0.5, 1, 1.5, 2]) {
      const clock = new PlaybackClock(3500, schedule);
      clock.seek(100);
      clock.setSpeed(speed);
      clock.play();
      clock.play();
      expect(schedule.pending.size).toBe(1);
      schedule.advance(100);
      expect(clock.getSnapshot().position).toBe(100 + 100 * speed);
      clock.restart();
      expect(clock.getSnapshot()).toEqual({ position: 0, playing: false, speed });
      expect(schedule.pending.size).toBe(0);
    }
  });
});
