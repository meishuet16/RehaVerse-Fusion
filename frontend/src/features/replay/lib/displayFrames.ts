/** P4-private display inputs. No landmark projection, geometry or wire adapter. */
export interface DisplayPoint {
  readonly id: number;
  readonly x: number;
  readonly y: number;
  readonly usable: boolean;
}

export interface DisplayFrame {
  readonly frameId: number;
  readonly tMs: number;
  readonly points: readonly DisplayPoint[];
  readonly usable: boolean;
  readonly continuousFromPrevious: boolean;
}

export type DisplayEdge = readonly [number, number];

export function validateDisplayFrame(frame: DisplayFrame): boolean {
  if (
    !frame ||
    !Array.isArray(frame.points) ||
    typeof frame.usable !== 'boolean' ||
    typeof frame.continuousFromPrevious !== 'boolean'
  )
    return false;
  const ids = frame.points.map((p) => p.id);
  return (
    Number.isSafeInteger(frame.frameId) &&
    frame.frameId >= 0 &&
    Number.isFinite(frame.tMs) &&
    frame.tMs >= 0 &&
    new Set(ids).size === ids.length &&
    frame.points.every(
      (p) =>
        p &&
        typeof p.usable === 'boolean' &&
        Number.isSafeInteger(p.id) &&
        p.id >= 0 &&
        Number.isFinite(p.x) &&
        Number.isFinite(p.y) &&
        p.x >= 0 &&
        p.x <= 100 &&
        p.y >= 0 &&
        p.y <= 100,
    )
  );
}
