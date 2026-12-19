/**
 * The two offline studies shown in the Research Lab and how their metrics read.
 * These are protocol definitions (what is compared and how), never results.
 * Model ids match those published by the offline pipeline.
 */

export type TaskId = 'KIMORE_CTS_REGRESSION' | 'UIPRMD_M07_BINARY';
export type MetricDirection = 'lower' | 'higher';
export type ModelKind = 'Baseline' | 'Feature model' | 'Neural network' | 'Other model';

export interface MetricDefinition {
  key: string;
  label: string;
  shortLabel: string;
  direction: MetricDirection;
  /** Unit text shown next to values; null for unitless scores. */
  unit: string | null;
  digits: number;
  /** Fixed axis maximum for bounded scores; null to scale from the data. */
  fixedMax: number | null;
}

export interface ModelDefinition {
  id: string;
  name: string;
  kind: ModelKind;
}

export interface StudyDefinition {
  id: TaskId;
  dataset: string;
  shortName: string;
  title: string;
  role: 'Primary study' | 'Fallback study';
  datasetDetail: string;
  question: string;
  protocol: string;
  primaryMetric: MetricDefinition;
  /** Class recall metrics (classification only), in label order. */
  recallMetrics: Array<{ key: string; label: string }>;
  baselineModel: string;
  models: ModelDefinition[];
}

const CNN: ModelDefinition = { id: 'cnn1d', name: '1D CNN (trained from scratch)', kind: 'Neural network' };

export const STUDIES: StudyDefinition[] = [
  {
    id: 'KIMORE_CTS_REGRESSION',
    dataset: 'KIMORE',
    shortName: 'KIMORE',
    title: 'Total-score regression',
    role: 'Primary study',
    datasetDetail: 'KIMORE, Exercise 1 · Kinect skeleton sequences',
    question:
      'How closely can each model estimate the Exercise 1 clinical total score (cTS) for a new participant if recording links are verified?',
    protocol:
      'Five fixed subject-grouped folds; every recording is predicted once by a model that never saw its subject.',
    primaryMetric: {
      key: 'mae',
      label: 'Mean absolute error',
      shortLabel: 'MAE',
      direction: 'lower',
      unit: 'TS points',
      digits: 2,
      fixedMax: null,
    },
    recallMetrics: [],
    baselineModel: 'train_fold_mean',
    models: [
      { id: 'train_fold_mean', name: 'Training-fold mean', kind: 'Baseline' },
      { id: 'ridge', name: 'Ridge regression', kind: 'Feature model' },
      CNN,
    ],
  },
  {
    id: 'UIPRMD_M07_BINARY',
    dataset: 'UIPRMD',
    shortName: 'UI-PRMD',
    title: 'Correct vs suboptimal',
    role: 'Fallback study',
    datasetDetail: 'UI-PRMD, movement m07 (shoulder abduction) · Kinect skeletons',
    question:
      'How well can each model separate correct from deliberately suboptimal repetitions on unseen subjects?',
    protocol:
      'Five fixed subject-wise folds; repetitions from one subject are never split between training and testing.',
    primaryMetric: {
      key: 'macro_f1',
      label: 'Macro-F1',
      shortLabel: 'Macro-F1',
      direction: 'higher',
      unit: null,
      digits: 2,
      fixedMax: 1,
    },
    recallMetrics: [
      { key: 'recall_correct', label: 'Recall, correct' },
      { key: 'recall_suboptimal', label: 'Recall, suboptimal' },
    ],
    baselineModel: 'majority_class',
    models: [
      { id: 'majority_class', name: 'Majority class', kind: 'Baseline' },
      { id: 'logreg', name: 'Logistic regression', kind: 'Feature model' },
      CNN,
    ],
  },
];

export function studyFor(taskId: string): StudyDefinition | undefined {
  return STUDIES.find((study) => study.id === taskId);
}

export function modelDefinition(study: StudyDefinition, modelId: string): ModelDefinition {
  return study.models.find((m) => m.id === modelId) ?? { id: modelId, name: modelId, kind: 'Other model' };
}

export function formatMetric(metric: MetricDefinition, value: number | undefined): string {
  if (value === undefined) return 'Not reported';
  return value.toFixed(metric.digits);
}

export function directionText(metric: MetricDefinition): string {
  return metric.direction === 'lower' ? 'Lower is better' : 'Higher is better';
}
