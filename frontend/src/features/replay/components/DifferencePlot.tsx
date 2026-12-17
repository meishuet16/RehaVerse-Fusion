import { useState } from 'react';
import { DifferenceTable } from './EvidencePanel';
import { validDifference } from '../lib/suppliedDifferences';
import type { SuppliedDifference } from '../lib/suppliedDifferences';
import { DEFAULT_MAX_OBSERVATION_GAP_MS } from '../lib/observationPolicy';

/** A display-only plot of supplied values, broken across missing observations. */
export function DifferencePlot({
  rows: suppliedRows,
  onSelect,
  axis = 'attempt-time',
}: {
  rows: readonly SuppliedDifference[];
  onSelect?: (index: number) => void;
  axis?: 'attempt-time' | 'phase';
}) {
  const [absolute, setAbsolute] = useState(false);
  const [side, setSide] = useState<'left' | 'right'>('left');
  const bilateral = suppliedRows.some((row) => row.rightSignedDegrees !== undefined);
  const rows =
    side === 'right' && bilateral
      ? suppliedRows.map((row) => ({ ...row, signedDegrees: row.rightSignedDegrees ?? null }))
      : suppliedRows;
  const valid = (row: SuppliedDifference) =>
    validDifference(row) &&
    row.signedDegrees !== null &&
    Number.isFinite(row.signedDegrees) &&
    Number.isFinite(row.attemptMs) &&
    row.attemptMs >= 0;
  if (!rows.length || rows.length > 600) return <p>Angle difference unavailable: no valid mapped values.</p>;
  const duration = rows.reduce((max, row) => (valid(row) ? Math.max(max, row.attemptMs) : max), 1);
  const extent = rows.reduce(
    (max, row) => (valid(row) ? Math.max(max, Math.abs(row.signedDegrees!)) : max),
    1,
  );
  const x = (row: SuppliedDifference, i: number) =>
    20 + 360 * (axis === 'phase' ? i / Math.max(1, rows.length - 1) : row.attemptMs / duration);
  const y = (row: SuppliedDifference) =>
    70 - (50 * (absolute ? Math.abs(row.signedDegrees!) : row.signedDegrees!)) / extent;
  return (
    <section className="rv-difference" aria-label="Movement difference timeline">
      <p>
        DTW-paired angle differences —{' '}
        {axis === 'phase' ? 'DTW phase (0–100%)' : 'original attempt time (seconds)'};{' '}
        {absolute ? 'absolute' : 'signed'} angle difference (degrees). No clinical threshold.
      </p>
      <p>
        {axis === 'attempt-time'
          ? 'DTW-paired differences plotted against original attempt time; these are not same-time, unwarped comparisons.'
          : 'Differences between DTW-paired original samples; phase spacing does not preserve movement speed.'}
      </p>
      <p>
        Signed = attempt minus DTW-paired reference; absolute = magnitude of that difference. Supplied values
        are estimates, not medical correctness or recovery scores.
      </p>
      {bilateral && (
        <label>
          Anatomical side{' '}
          <select value={side} onChange={(event) => setSide(event.target.value as 'left' | 'right')}>
            <option value="left">Left</option>
            <option value="right">Right</option>
          </select>
        </label>
      )}
      <label>
        Difference display{' '}
        <select
          value={absolute ? 'absolute' : 'signed'}
          onChange={(event) => setAbsolute(event.target.value === 'absolute')}
        >
          <option value="signed">Signed degrees</option>
          <option value="absolute">Absolute degrees</option>
        </select>
      </label>
      <svg
        viewBox="0 0 400 140"
        role="img"
        aria-label={`Supplied DTW-paired angle difference over ${axis === 'phase' ? 'DTW phase' : 'original attempt time'}`}
      >
        <line x1="20" x2="380" y1="70" y2="70" stroke="var(--color-text-subtle)" />
        <text x="20" y="125" fontSize="10">
          0{axis === 'phase' ? '%' : ' s'}
        </text>
        <text x="340" y="125" fontSize="10">
          {axis === 'phase' ? '100%' : `${(duration / 1000).toFixed(3)} s`}
        </text>
        <text x="20" y="15" fontSize="10">
          {extent.toFixed(2)} deg
        </text>
        <text x="20" y={absolute ? 68 : 115} fontSize="10">
          {absolute ? '0' : (-extent).toFixed(2)} deg
        </text>
        {rows.map((row, i) => {
          const prev = rows[i - 1];
          return valid(row) ? (
            <g key={i}>
              {prev &&
                valid(prev) &&
                !row.gapBefore &&
                row.attemptMs >= prev.attemptMs &&
                row.attemptMs - prev.attemptMs <= DEFAULT_MAX_OBSERVATION_GAP_MS && (
                  <line
                    data-testid="difference-segment"
                    x1={x(prev, i - 1)}
                    y1={y(prev)}
                    x2={x(row, i)}
                    y2={y(row)}
                    stroke="var(--color-series-attempt)"
                  />
                )}
              <circle cx={x(row, i)} cy={y(row)} r="2" fill="var(--color-series-attempt)" />
            </g>
          ) : null;
        })}
      </svg>
      {!rows.some(valid) && <p>No measured angle differences available.</p>}
      <details open>
        <summary>Difference values and seek controls</summary>
        <div className="rv-difference-table" role="region" aria-label="Angle difference table" tabIndex={0}>
          <DifferenceTable rows={rows} onSelect={onSelect} absolute={absolute} />
        </div>
      </details>
    </section>
  );
}
