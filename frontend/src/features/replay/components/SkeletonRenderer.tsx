import { validateDisplayFrame } from '../lib/displayFrames';
import type { DisplayEdge, DisplayFrame } from '../lib/displayFrames';

interface Props {
  frame: DisplayFrame | null;
  edges: readonly DisplayEdge[];
  label: string;
  series: 'reference' | 'attempt';
}

/** Draws caller-projected 0..100 display coordinates. Never derives missing joints. */
export function SkeletonRenderer({ frame, edges, label, series }: Props) {
  if (!frame || !validateDisplayFrame(frame) || !frame.usable || !frame.points.some((p) => p.usable)) {
    return (
      <p role="status" className="rv-viewport__empty">
        Movement frame unavailable
      </p>
    );
  }
  const points = new Map(frame.points.filter((p) => p.usable).map((p) => [p.id, p]));
  const colour = series === 'reference' ? 'var(--color-series-reference)' : 'var(--color-series-attempt)';
  return (
    <svg viewBox="0 0 100 100" width="100%" height="100%" role="img" aria-label={label}>
      <title>
        {label}: original timestamp {(frame.tMs / 1000).toFixed(3)} s
      </title>
      {edges.map(([from, to], index) => {
        const a = points.get(from);
        const b = points.get(to);
        return a && b ? (
          <line
            key={index}
            x1={a.x}
            y1={a.y}
            x2={b.x}
            y2={b.y}
            stroke={colour}
            strokeWidth="1.5"
            strokeDasharray={series === 'attempt' ? '3 2' : undefined}
          />
        ) : null;
      })}
      {[...points.values()].map((p) => (
        <circle key={p.id} cx={p.x} cy={p.y} r="1.5" fill={colour} />
      ))}
    </svg>
  );
}
