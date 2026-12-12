import type { BenchmarkRun } from '../../../shared/types/contracts';
import { modelDefinition, type ModelDefinition, type StudyDefinition } from './studies';

/**
 * Comparison policy
 * - Runs are compared only within one group: same task, dataset version and split.
 * - Each model contributes at most one run to a comparison. If a model has more
 *   than one published run in a group, none of them is plotted: the Research Lab
 *   never picks the best of several test results. All runs stay visible in the
 *   experiment explorer.
 */
export interface ComparisonGroup {
  key: string;
  taskId: string;
  datasetVersion: string;
  splitId: string;
  runs: BenchmarkRun[];
}

export interface ModelEntry {
  model: ModelDefinition;
  /** Every published run of this model in the group. */
  runs: BenchmarkRun[];
  /** The single comparable run, or null when there is none or more than one. */
  run: BenchmarkRun | null;
}

export function groupKey(run: Pick<BenchmarkRun, 'task_id' | 'dataset_version' | 'split_id'>): string {
  return `${run.task_id}|${run.dataset_version}|${run.split_id}`;
}

export function groupRuns(runs: BenchmarkRun[], taskId: string): ComparisonGroup[] {
  const groups = new Map<string, ComparisonGroup>();
  for (const run of runs) {
    if (run.task_id !== taskId) continue;
    const key = groupKey(run);
    const group = groups.get(key) ?? {
      key,
      taskId,
      datasetVersion: run.dataset_version,
      splitId: run.split_id,
      runs: [],
    };
    group.runs.push(run);
    groups.set(key, group);
  }
  return [...groups.values()]
    .map((g) => ({ ...g, runs: [...g.runs].sort((a, b) => a.run_id.localeCompare(b.run_id)) }))
    .sort((a, b) => a.key.localeCompare(b.key));
}

export function groupLabel(group: ComparisonGroup): string {
  return `${group.datasetVersion} · ${group.splitId}`;
}

/** Planned models first, in protocol order, then any other published model. */
export function modelEntries(group: ComparisonGroup | null, study: StudyDefinition): ModelEntry[] {
  const runs = group?.runs ?? [];
  const ids = [...study.models.map((m) => m.id)];
  for (const run of runs) if (!ids.includes(run.model)) ids.push(run.model);
  return ids.map((id) => {
    const modelRuns = runs.filter((run) => run.model === id);
    return {
      model: modelDefinition(study, id),
      runs: modelRuns,
      run: modelRuns.length === 1 ? modelRuns[0] : null,
    };
  });
}

/** The coverage sentence when every run in the group reports the same one. */
export function sharedCoverage(group: ComparisonGroup | null): string | null {
  if (!group || group.runs.length === 0) return null;
  const first = group.runs[0].coverage;
  return group.runs.every((run) => run.coverage === first) ? first : null;
}
