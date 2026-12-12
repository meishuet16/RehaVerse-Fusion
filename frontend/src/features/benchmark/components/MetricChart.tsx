import { ArrowDown, ArrowUp } from 'lucide-react';
import { useId, useState } from 'react';
import { cx } from '../../../shared/utils/cx';
import { axisTicks, type ComparisonRow } from '../model/comparison';
import { formatMetric, type MetricDefinition } from '../model/studies';

interface MetricChartProps {
  rows: ComparisonRow[];
  metric: MetricDefinition;
  /** Accessible title of the figure. */
  title: string;
}

function pct(value: number, max: number): string {
  return `${Math.min(100, Math.max(0, (value / max) * 100))}%`;
}

function missingText(row: ComparisonRow): string {
  if (row.entry.runs.length > 1) return `${row.entry.runs.length} runs · not compared`;
  if (row.entry.run) return 'Metric not reported';
  return 'No published result';
}

function ciText(row: ComparisonRow, metric: MetricDefinition): string | null {
  const r = row.reading;
  if (!r || r.lower === undefined || r.upper === undefined) return null;
  return `95% CI ${formatMetric(metric, r.lower)}–${formatMetric(metric, r.upper)}`;
}

/**
 * Horizontal bars from zero with 95% interval whiskers, one row per model.
 * Every value is visible as text; the table view gives the same numbers in a grid.
 */
export function MetricChart({ rows, metric, title }: MetricChartProps) {
  const [view, setView] = useState<'chart' | 'table'>('chart');
  const captionId = useId();
  const readings = rows.flatMap((r) => (r.reading ? [r.reading.upper ?? r.reading.value] : []));
  const ticks = axisTicks(Math.max(0, ...readings), metric.fixedMax);
  const max = ticks[ticks.length - 1];
  const Arrow = metric.direction === 'lower' ? ArrowDown : ArrowUp;
  const axisLabel = `${metric.shortLabel}${metric.unit ? ` (${metric.unit})` : ''}`;
  const measured = rows.filter((r) => r.reading).length;

  return (
    <figure className="rv-chart" aria-labelledby={captionId}>
      <div className="rv-chart__bar">
        <figcaption id={captionId} className="rv-chart__caption">
          <span className="rv-visually-hidden">{title}. </span>
          <span className="rv-chart__direction">
            <Arrow aria-hidden="true" />
            {metric.direction === 'lower' ? 'Lower is better' : 'Higher is better'}
          </span>
          <span className="rv-chart__summary">
            {measured} of {rows.length} models with a comparable result · bars start at 0
          </span>
        </figcaption>
        <div className="rv-chart__view" role="group" aria-label="Display">
          {(['chart', 'table'] as const).map((option) => (
            <button
              key={option}
              type="button"
              className="rv-chart__view-btn"
              aria-pressed={view === option}
              onClick={() => setView(option)}
            >
              {option === 'chart' ? 'Chart' : 'Table'}
            </button>
          ))}
        </div>
      </div>

      {view === 'chart' ? (
        <div className="rv-chart__plot">
          <ul className="rv-chart__rows">
            {rows.map((row) => {
              const r = row.reading;
              const ci = ciText(row, metric);
              return (
                <li
                  key={row.entry.model.id}
                  className={cx(
                    'rv-chart__row',
                    row.isBaseline && 'rv-chart__row--baseline',
                    row.isBest && 'rv-chart__row--best',
                    !r && 'rv-chart__row--missing',
                  )}
                >
                  <div className="rv-chart__label">
                    <span className="rv-chart__name">{row.entry.model.name}</span>
                    <span className="rv-chart__kind">
                      {row.entry.model.kind}
                      {row.isBest && (
                        <span className="rv-chart__best">
                          {metric.direction === 'lower' ? 'Lowest observed' : 'Highest observed'}
                        </span>
                      )}
                    </span>
                  </div>
                  <div className="rv-chart__track" aria-hidden="true">
                    {ticks.map((t) => (
                      <span key={t} className="rv-chart__grid" style={{ left: pct(t, max) }} />
                    ))}
                    {r ? (
                      <>
                        <span className="rv-chart__fill" style={{ width: pct(r.value, max) }} />
                        {r.lower !== undefined && r.upper !== undefined && (
                          <span
                            className="rv-chart__ci"
                            style={{
                              left: pct(r.lower, max),
                              width: `calc(${pct(r.upper, max)} - ${pct(r.lower, max)})`,
                            }}
                          />
                        )}
                      </>
                    ) : (
                      <span className="rv-chart__empty-track" />
                    )}
                  </div>
                  <div className="rv-chart__value">
                    {r ? (
                      <>
                        <span className="rv-chart__number">{formatMetric(metric, r.value)}</span>
                        <span className="rv-chart__ci-text">{ci ?? 'No interval reported'}</span>
                      </>
                    ) : (
                      <span className="rv-chart__ci-text">{missingText(row)}</span>
                    )}
                  </div>
                </li>
              );
            })}
          </ul>
          <div className="rv-chart__axis" aria-hidden="true">
            <span />
            <div className="rv-chart__ticks">
              {ticks.map((t) => (
                <span key={t} style={{ left: pct(t, max) }}>
                  {Number(t.toFixed(2))}
                </span>
              ))}
            </div>
            <span />
          </div>
          <p className="rv-chart__axis-title" aria-hidden="true">
            {axisLabel}
          </p>
        </div>
      ) : (
        <div className="rv-chart__table-wrap">
          <table className="rv-lab-table">
            <caption className="rv-visually-hidden">{title}</caption>
            <thead>
              <tr>
                <th scope="col">Model</th>
                <th scope="col">Type</th>
                <th scope="col">{axisLabel}</th>
                <th scope="col">95% interval</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.entry.model.id}>
                  <th scope="row">
                    {row.entry.model.name}
                    {row.isBest && (
                      <span className="rv-chart__best">
                        {metric.direction === 'lower' ? 'Lowest observed' : 'Highest observed'}
                      </span>
                    )}
                  </th>
                  <td>{row.entry.model.kind}</td>
                  <td>{row.reading ? formatMetric(metric, row.reading.value) : missingText(row)}</td>
                  <td>
                    {row.reading?.lower !== undefined && row.reading.upper !== undefined
                      ? `${formatMetric(metric, row.reading.lower)}–${formatMetric(metric, row.reading.upper)}`
                      : 'Not reported'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </figure>
  );
}
