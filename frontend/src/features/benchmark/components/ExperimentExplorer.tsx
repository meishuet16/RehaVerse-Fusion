import { useState } from 'react';
import { Button, Card, CardHeader, Field, Select } from '../../../shared/components';
import type { BenchmarkRun } from '../../../shared/types/contracts';
import { readMetric } from '../model/comparison';
import { groupKey, groupLabel, type ComparisonGroup } from '../model/groups';
import { formatMetric, modelDefinition, type StudyDefinition } from '../model/studies';
import { RunDetails } from './RunDetails';

const ALL = '';

interface ExperimentExplorerProps {
  study: StudyDefinition;
  runs: BenchmarkRun[];
  groups: ComparisonGroup[];
}

/** Every published run of the study, filterable, with a details drawer per run. */
export function ExperimentExplorer({ study, runs, groups }: ExperimentExplorerProps) {
  const [model, setModel] = useState(ALL);
  const [group, setGroup] = useState(ALL);
  const [selected, setSelected] = useState<string | null>(null);
  const metric = study.primaryMetric;
  const headingId = `lab-${study.id}-explorer`;

  const modelIds = [...new Set(runs.map((r) => r.model))];
  const visible = runs.filter(
    (run) => (model === ALL || run.model === model) && (group === ALL || groupKey(run) === group),
  );

  return (
    <Card aria-labelledby={headingId}>
      <CardHeader
        titleId={headingId}
        title="Experiment explorer"
        description={`All ${runs.length} published ${runs.length === 1 ? 'run' : 'runs'} for this study. Open a run for its full record.`}
      />
      <div className="rv-explorer__filters">
        <Field label="Model">
          <Select
            value={model}
            onChange={(e) => setModel(e.target.value)}
            options={[
              { value: ALL, label: 'All models' },
              ...modelIds.map((id) => ({ value: id, label: modelDefinition(study, id).name })),
            ]}
          />
        </Field>
        <Field label="Comparison group">
          <Select
            value={group}
            onChange={(e) => setGroup(e.target.value)}
            options={[
              { value: ALL, label: 'All groups' },
              ...groups.map((g) => ({ value: g.key, label: groupLabel(g) })),
            ]}
          />
        </Field>
        <p className="rv-explorer__count" role="status">
          {visible.length} of {runs.length} shown
        </p>
      </div>

      {visible.length === 0 ? (
        <div className="rv-lab-state rv-explorer__none">
          <p>No runs match these filters.</p>
          <Button
            variant="secondary"
            size="sm"
            onClick={() => {
              setModel(ALL);
              setGroup(ALL);
            }}
          >
            Clear filters
          </Button>
        </div>
      ) : (
        <div className="rv-explorer__table" role="region" aria-label="Published runs" tabIndex={0}>
          <table className="rv-lab-table">
            <thead>
              <tr>
                <th scope="col">Model</th>
                <th scope="col">
                  {metric.shortLabel}
                  <span className="rv-visually-hidden">, {metric.direction} is better</span>
                </th>
                <th scope="col">Dataset version</th>
                <th scope="col">Split</th>
                <th scope="col">Seed</th>
                <th scope="col">
                  <span className="rv-visually-hidden">Details</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {visible.map((run) => {
                const reading = readMetric(run, metric.key);
                const name = modelDefinition(study, run.model).name;
                return (
                  <tr key={run.run_id}>
                    <th scope="row">
                      <span className="rv-explorer__model">{name}</span>
                      <span className="rv-explorer__runid">{run.run_id}</span>
                    </th>
                    <td>
                      {reading ? (
                        <>
                          <span className="rv-explorer__metric">{formatMetric(metric, reading.value)}</span>
                          {reading.lower !== undefined && reading.upper !== undefined && (
                            <span className="rv-explorer__ci">
                              {formatMetric(metric, reading.lower)}–{formatMetric(metric, reading.upper)}
                            </span>
                          )}
                        </>
                      ) : (
                        'Not reported'
                      )}
                    </td>
                    <td>{run.dataset_version}</td>
                    <td className="rv-explorer__mono">{run.split_id}</td>
                    <td className="rv-explorer__mono">{run.seed}</td>
                    <td className="rv-explorer__action">
                      <Button
                        variant="ghost"
                        size="sm"
                        aria-label={`Details for ${name}, ${run.run_id}`}
                        onClick={() => setSelected(run.run_id)}
                      >
                        Details
                      </Button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      <RunDetails study={study} runId={selected} onClose={() => setSelected(null)} />
    </Card>
  );
}
