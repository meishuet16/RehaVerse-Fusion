import { Card, CardHeader, Field, Select, StatusLabel } from '../../../shared/components';
import type { LabDataState } from '../api/useBenchmarkData';
import { comparisonRows, studyStatus } from '../model/comparison';
import { groupLabel, groupRuns, modelEntries, type ComparisonGroup } from '../model/groups';
import { directionText, type StudyDefinition } from '../model/studies';
import { DataStatePanel, NoResultsPanel } from './DataStatePanel';
import { ExperimentExplorer } from './ExperimentExplorer';
import { FindingsPanel } from './FindingsPanel';
import { MetricChart } from './MetricChart';
import { StudyContext } from './StudyContext';
import { isFixture } from '../model/validation';
import { StudyDetails } from './StudyDetails';

interface StudyPanelProps {
  study: StudyDefinition;
  data: LabDataState;
  onRetry: () => void;
  selectedGroupKey: string | null;
  onSelectGroup: (key: string) => void;
}

export function StudyPanel({ study, data, onRetry, selectedGroupKey, onSelectGroup }: StudyPanelProps) {
  const groups: ComparisonGroup[] = data.kind === 'ready' ? groupRuns(data.runs, study.id) : [];
  const group = groups.find((g) => g.key === selectedGroupKey) ?? groups[0] ?? null;
  const entries = modelEntries(group, study);
  const metric = study.primaryMetric;
  const rows = comparisonRows(entries, study, metric);
  const headingId = `lab-${study.id}-comparison`;
  const taskRuns = data.kind === 'ready' ? data.runs.filter((run) => run.task_id === study.id) : [];

  return (
    <div className="rv-lab-study">
      <div className="rv-lab-study__intro">
        <div className="rv-lab-study__labels">
          <StatusLabel tone={study.role === 'Primary study' ? 'brand' : 'neutral'}>{study.role}</StatusLabel>
          <StatusLabel tone={data.kind === 'ready' && group ? 'success' : 'neutral'}>
            {group?.runs.some(isFixture) ? 'Synthetic example' : studyStatus(study, data)}
          </StatusLabel>
        </div>
        <p className="rv-lab-study__question">{study.question}</p>
      </div>

      {data.kind === 'ready' && (
        <div className="rv-evidence-note">
          {group && group.runs.some(isFixture) ? (
            <>
              <strong>Synthetic test fixture</strong> Demonstration values only. These are not research
              findings.
            </>
          ) : !group && study.id === 'KIMORE_CTS_REGRESSION' ? (
            <>
              <strong>Regression blocked</strong> Clinical scores cover the whole exercise. The source
              provides no reliable link to individual recordings.
            </>
          ) : !group ? (
            <>
              <strong>Publication disabled</strong> The m07 study has been evaluated offline. Aggregate
              results remain private pending owner confirmation.
            </>
          ) : (
            <>
              <strong>Published evidence</strong> Only verified aggregate measures from this comparison group
              are shown.
            </>
          )}
        </div>
      )}
      <StudyContext study={study} group={group} entries={entries} known={data.kind === 'ready'} />

      <div className="rv-lab-main">
        <Card className="rv-lab-main__primary" aria-labelledby={headingId}>
          <CardHeader
            titleId={headingId}
            title="Model comparison"
            description={`${metric.label}${metric.unit ? ` (${metric.unit})` : ''} on held-out subjects · ${directionText(metric)}`}
          />
          {groups.length > 1 && (
            <div className="rv-lab-group-select">
              <Field
                label="Comparison group"
                hint="Only runs with the same dataset version and split are compared."
              >
                <Select
                  value={group?.key}
                  onChange={(event) => onSelectGroup(event.target.value)}
                  options={groups.map((g) => ({ value: g.key, label: groupLabel(g) }))}
                />
              </Field>
            </div>
          )}
          {data.kind !== 'ready' ? (
            <DataStatePanel state={data} onRetry={onRetry} />
          ) : !group ? (
            <NoResultsPanel
              title="No published results yet"
              description="Results appear here only after a run is completed, checked and approved for publication."
            />
          ) : (
            <MetricChart
              rows={rows}
              metric={metric}
              title={`${study.shortName}: ${metric.label} by model, ${directionText(metric).toLowerCase()}`}
            />
          )}
        </Card>

        <FindingsPanel study={study} rows={rows} hasResults={data.kind === 'ready' && group !== null} />
      </div>

      {data.kind === 'ready' && groups.length > 0 && (
        <ExperimentExplorer study={study} runs={taskRuns} groups={groups} />
      )}

      <StudyDetails study={study} rows={rows} runs={group?.runs ?? []} />
    </div>
  );
}
