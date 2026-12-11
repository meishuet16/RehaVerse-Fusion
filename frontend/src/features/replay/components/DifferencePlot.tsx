import { DifferenceTable } from './EvidencePanel';
import type { SuppliedDifference } from './EvidencePanel';

/** A display-only plot of supplied values, broken across missing observations. */
export function DifferencePlot({
  rows,
  onSelect,
}: {
  rows: readonly SuppliedDifference[];
  onSelect?: (index: number) => void;
}) {
  const valid = (row: SuppliedDifference) =>
    row.signedDegrees !== null &&
    Number.isFinite(row.signedDegrees) &&
    Number.isFinite(row.attemptMs) &&
    row.attemptMs >= 0;
  const duration = Math.max(1, ...rows.filter(valid).map((row) => row.attemptMs));
  const extent = Math.max(1, ...rows.filter(valid).map((row) => Math.abs(row.signedDegrees!)));
  const x = (row: SuppliedDifference) => 20 + (360 * row.attemptMs) / duration;
  const y = (row: SuppliedDifference) => 70 - (50 * row.signedDegrees!) / extent;
  return (
    <section aria-label="Movement difference timeline">
      <p>Attempt original time (seconds); signed angle difference (degrees). No clinical threshold.</p>
      <svg viewBox="0 0 400 140" role="img" aria-label="Supplied angle difference over original attempt time">
        <line x1="20" x2="380" y1="70" y2="70" stroke="var(--color-text-subtle)" />
        {rows.map((row, i) => {
          const prev = rows[i - 1];
          return valid(row) ? (
            <g key={i}>
              {prev &&
                valid(prev) &&
                row.attemptMs >= prev.attemptMs &&
                row.attemptMs - prev.attemptMs <= 250 && (
                  <line
                    data-testid="difference-segment"
                    x1={x(prev)}
                    y1={y(prev)}
                    x2={x(row)}
                    y2={y(row)}
                    stroke="var(--color-series-attempt)"
                  />
                )}
              <circle cx={x(row)} cy={y(row)} r="2" fill="var(--color-series-attempt)" />
            </g>
          ) : null;
        })}
      </svg>
      <DifferenceTable rows={rows} onSelect={onSelect} />
    </section>
  );
}
