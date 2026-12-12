import type { BenchmarkRun } from '../../../shared/types/contracts';

const LABELS: Record<string, string> = {
  confusion_00: 'Correct labelled correct',
  confusion_01: 'Correct labelled suboptimal',
  confusion_10: 'Suboptimal labelled correct',
  confusion_11: 'Suboptimal labelled suboptimal',
  mae: 'Mean absolute error',
  rmse: 'Root mean squared error',
  mean_signed_error: 'Mean signed error',
  mae_subject_weighted: 'MAE, subject-weighted',
  macro_f1: 'Macro-F1',
  recall_correct: 'Recall, correct',
  recall_suboptimal: 'Recall, suboptimal',
};

export interface MetricLine {
  key: string;
  label: string;
  value: number;
  lower?: number;
  upper?: number;
}

/** Every reported metric of a run, with its interval folded in, in a stable order. */
export function metricLines(run: BenchmarkRun): MetricLine[] {
  const keys = Object.keys(run.metrics).filter((k) => !k.endsWith('_ci_lower') && !k.endsWith('_ci_upper'));
  const order = Object.keys(LABELS);
  keys.sort((a, b) => {
    const ia = order.indexOf(a);
    const ib = order.indexOf(b);
    return (ia === -1 ? 99 : ia) - (ib === -1 ? 99 : ib) || a.localeCompare(b);
  });
  return keys.map((key) => ({
    key,
    label: LABELS[key] ?? key,
    value: run.metrics[key],
    lower: run.metrics[`${key}_ci_lower`],
    upper: run.metrics[`${key}_ci_upper`],
  }));
}
