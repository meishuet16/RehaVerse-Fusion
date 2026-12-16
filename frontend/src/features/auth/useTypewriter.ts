import { useEffect, useState } from 'react';

function prefersReducedMotion(): boolean {
  // Environments without matchMedia (tests) and users who ask for less motion see the text at once.
  if (typeof window.matchMedia !== 'function') return true;
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

/**
 * Types the given lines one after another. Returns the text shown so far per
 * line, the index of the line being typed (null when finished) and whether
 * typing has finished.
 */
export function useTypewriter(lines: readonly string[], startDelayMs = 500) {
  const instant = prefersReducedMotion();
  const [typed, setTyped] = useState<string[]>(() => (instant ? [...lines] : lines.map(() => '')));
  const [active, setActive] = useState<number | null>(instant ? null : 0);

  useEffect(() => {
    if (instant) return;
    const timers: number[] = [];
    let line = 0;
    let chars = 0;

    const tick = () => {
      chars += 1;
      const current = lines[line] ?? '';
      // Capture now: `line` changes below, before React runs the updater.
      const target = line;
      const shown = current.slice(0, chars);
      setTyped((prev) => prev.map((text, i) => (i === target ? shown : text)));
      if (chars < current.length) {
        timers.push(window.setTimeout(tick, 55 + Math.random() * 35));
      } else if (line < lines.length - 1) {
        line += 1;
        chars = 0;
        setActive(line);
        timers.push(window.setTimeout(tick, 250));
      } else {
        setActive(null);
      }
    };
    timers.push(window.setTimeout(tick, startDelayMs));
    return () => timers.forEach((id) => window.clearTimeout(id));
  }, [instant, lines, startDelayMs]);

  return { typed, active, done: active === null };
}
