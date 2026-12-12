import type { BenchmarkRun } from '../../../shared/types/contracts';
import type { LabDataState } from '../api/useBenchmarkData';
import type { ModelEntry } from './groups';
import { formatMetric, type MetricDefinition, type StudyDefinition } from './studies';

export interface MetricReading {
  value: number;
  lower?: number;
  upper?: number;
}

/** A metric with its 95% interval, when the interval is complete and ordered. */
export function readMetric(run: BenchmarkRun | null, key: string): MetricReading | null {
  if (!run) return null;
  const value = run.metrics[key];
  if (value === undefined) return null;
  const lower = run.metrics[`${key}_ci_lower`];
  const upper = run.metrics[`${key}_ci_upper`];
  const hasCi = lower !== undefined && upper !== undefined && lower <= value && value <= upper;
  return hasCi ? { value, lower, upper } : { value };
}

export interface ComparisonRow {
  entry: ModelEntry;
  reading: MetricReading | null;
  isBaseline: boolean;
  isBest: boolean;
}

/** Rows for the chart; "best observed" only when at least two comparable values exist and there is no tie. */
export function comparisonRows(entries: ModelEntry[], study: StudyDefinition, metric: MetricDefinition) {
  const rows: ComparisonRow[] = entries.map((entry) => ({
    entry,
    reading: readMetric(entry.run, metric.key),
    isBaseline: entry.model.id === study.baselineModel,
    isBest: false,
  }));
  const measured = rows.filter((r) => r.reading);
  if (measured.length >= 2) {
    const values = measured.map((r) => r.reading!.value);
    const best = metric.direction === 'lower' ? Math.min(...values) : Math.max(...values);
    const winners = measured.filter((r) => r.reading!.value === best);
    if (winners.length === 1) winners[0].isBest = true;
  }
  return rows;
}

/** Evenly spaced axis ticks from zero to a rounded maximum. */
export function axisTicks(maxValue: number, fixedMax: number | null): number[] {
  if (fixedMax !== null) return [0, 0.25, 0.5, 0.75, 1].map((t) => t * fixedMax);
  const target = maxValue > 0 ? maxValue : 1;
  const rough = target / 4;
  const magnitude = 10 ** Math.floor(Math.log10(rough));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * magnitude).find((s) => s >= rough) ?? rough;
  const count = Math.ceil(target / step);
  return Array.from({ length: count + 1 }, (_, i) => Number((i * step).toPrecision(6)));
}

export interface Finding {
  model: string;
  text: string;
  tone: 'better' | 'worse' | 'same';
}

function intervalsOverlap(a: MetricReading, b: MetricReading): boolean | null {
  if (a.lower === undefined || a.upper === undefined || b.lower === undefined || b.upper === undefined)
    return null;
  return a.lower <= b.upper && b.lower <= a.upper;
}

/** Plain-language point differences against the study baseline, with honest direction. */
export function baselineFindings(rows: ComparisonRow[], metric: MetricDefinition): Finding[] {
  const baseline = rows.find((r) => r.isBaseline);
  if (!baseline?.reading) return [];
  const unit = metric.unit ? ` ${metric.unit}` : '';
  return rows
    .filter((r) => !r.isBaseline && r.reading)
    .map((r) => {
      const diff = r.reading!.value - baseline.reading!.value;
      const size = formatMetric(metric, Math.abs(diff));
      const improves = metric.direction === 'lower' ? diff < 0 : diff > 0;
      const comparative =
        metric.direction === 'lower' ? (diff < 0 ? 'lower' : 'higher') : diff > 0 ? 'higher' : 'lower';
      const overlap = intervalsOverlap(r.reading!, baseline.reading!);
      const qualifier =
        overlap === null
          ? ''
          : overlap
            ? ' Their 95% intervals overlap, so the difference is not clearly established.'
            : ' Their 95% intervals do not overlap.';
      if (Number(size) === 0) {
        return {
          model: r.entry.model.name,
          tone: 'same' as const,
          text: `Same ${metric.shortLabel} as the ${baseline.entry.model.name.toLowerCase()} at the reported precision.`,
        };
      }
      return {
        model: r.entry.model.name,
        tone: improves ? ('better' as const) : ('worse' as const),
        text: `${metric.shortLabel} ${size}${unit} ${comparative} than the ${baseline.entry.model.name.toLowerCase()} (${improves ? 'better' : 'worse'}).${qualifier}`,
      };
    });
}

export function studyStatus(study: StudyDefinition, data: LabDataState): string {
  if (data.kind !== 'ready') return 'Status not yet verified';
  return data.runs.some((run) => run.task_id === study.id) ? 'Results published' : 'No published results';
}
