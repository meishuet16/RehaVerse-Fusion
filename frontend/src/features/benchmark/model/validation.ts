import type { BenchmarkRun } from '../../../shared/types/contracts';
import { groupKey } from './groups';
import { studyFor } from './studies';

/** The response did not have the shape of a benchmark run list or record. */
export class InvalidBenchmarkResponse extends Error {
  constructor(message = 'Benchmark response failed validation.') {
    super(message);
    this.name = 'InvalidBenchmarkResponse';
  }
}

export interface ParsedRuns {
  runs: BenchmarkRun[];
  /** Records that failed client-side checks and are not shown. */
  excluded: number;
}

const STRING_FIELDS = [
  'run_id',
  'task_id',
  'dataset',
  'dataset_version',
  'split_id',
  'model',
  'commit',
  'coverage',
  'status',
  'artifact_ref',
] as const;

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function isSafeArtifactRef(ref: string): boolean {
  return ref.startsWith('docs/experiments/') && !ref.includes('..') && !/[\\:]/.test(ref);
}

/**
 * Check one record against the BenchmarkRun contract and the Research Lab's
 * eligibility rules. Returns null when it must not be shown.
 */
export function parseRun(value: unknown): BenchmarkRun | null {
  if (!isRecord(value)) return null;
  for (const field of STRING_FIELDS) {
    const text = value[field];
    if (typeof text !== 'string' || text.trim() === '') return null;
  }
  const seed = value.seed;
  if (typeof seed !== 'number' || !Number.isInteger(seed)) return null;
  const metrics = value.metrics;
  if (!isRecord(metrics)) return null;
  const cleanMetrics: Record<string, number> = {};
  for (const [name, metric] of Object.entries(metrics)) {
    if (typeof metric !== 'number' || !Number.isFinite(metric)) return null;
    cleanMetrics[name] = metric;
  }
  const limitations = value.limitations;
  if (!Array.isArray(limitations) || !limitations.every((item) => typeof item === 'string')) return null;

  const study = studyFor(value.task_id as string);
  if (!study || study.dataset !== value.dataset) return null;
  const counts = Object.keys(cleanMetrics).filter((key) => key.startsWith('confusion_'));
  if (
    counts.length &&
    (study.id !== 'UIPRMD_M07_BINARY' ||
      counts.length !== 4 ||
      counts.some(
        (k) =>
          !/^confusion_[01]{2}$/.test(k) || !Number.isSafeInteger(cleanMetrics[k]) || cleanMetrics[k] < 0,
      ))
  )
    return null;
  if (value.status !== 'COMPLETED') return null;
  if (!isSafeArtifactRef(value.artifact_ref as string)) return null;

  return {
    run_id: value.run_id as string,
    task_id: value.task_id as string,
    dataset: value.dataset as string,
    dataset_version: value.dataset_version as string,
    split_id: value.split_id as string,
    model: value.model as string,
    commit: value.commit as string,
    seed,
    metrics: cleanMetrics,
    coverage: value.coverage as string,
    status: value.status as string,
    artifact_ref: value.artifact_ref as string,
    limitations: limitations as string[],
  };
}

export function isFixture(run: BenchmarkRun): boolean {
  return /synthetic|test[-_ ]fixture|test-only/i.test(run.dataset_version);
}

/** Exclude ambiguous IDs and reject mixed evidence or inconsistent group coverage. */
export function parseRuns(payload: unknown): ParsedRuns {
  if (!Array.isArray(payload)) throw new InvalidBenchmarkResponse();
  const parsed = payload.map(parseRun);
  const valid = parsed.filter((run): run is BenchmarkRun => run !== null);
  const counts = new Map<string, number>();
  for (const run of valid) counts.set(run.run_id, (counts.get(run.run_id) ?? 0) + 1);
  // A repeated run id is ambiguous: show neither copy.
  const runs = valid.filter((run) => counts.get(run.run_id) === 1);
  if (runs.some(isFixture) && runs.some((run) => !isFixture(run))) throw new InvalidBenchmarkResponse();
  const coverage = new Map<string, string>();
  for (const run of runs) {
    const key = groupKey(run);
    if (coverage.has(key) && coverage.get(key) !== run.coverage) throw new InvalidBenchmarkResponse();
    coverage.set(key, run.coverage);
  }
  return { runs, excluded: payload.length - runs.length };
}
