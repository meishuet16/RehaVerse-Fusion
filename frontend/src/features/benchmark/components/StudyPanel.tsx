import { Card, CardHeader, Field, Select, StatusLabel } from '../../../shared/components';
import type { LabDataState } from '../api/useBenchmarkData';
import { groupLabel, groupRuns, modelEntries, type ComparisonGroup } from '../model/groups';
import { directionText, type StudyDefinition } from '../model/studies';
import { DataStatePanel, NoResultsPanel } from './DataStatePanel';
import { StudyContext } from './StudyContext';

interface StudyPanelProps {
  study: StudyDefinition;
  data: LabDataState;
  onRetry: () => void;
  selectedGroupKey: string | null;
  onSelectGroup: (key: string) => void;
}

export function studyStatus(study: StudyDefinition, data: LabDataState): string {
  if (data.kind !== 'ready') return 'Status not yet verified';
  return data.runs.some((run) => run.task_id === study.id) ? 'Results published' : 'No published results';
}

export function StudyPanel({ study, data, onRetry, selectedGroupKey, onSelectGroup }: StudyPanelProps) {
  const groups: ComparisonGroup[] = data.kind === 'ready' ? groupRuns(data.runs, study.id) : [];
  const group = groups.find((g) => g.key === selectedGroupKey) ?? groups[0] ?? null;
  const entries = modelEntries(group, study);
  const metric = study.primaryMetric;
  const headingId = `lab-${study.id}-comparison`;

  return (
    <div className="rv-lab-study">
      <div className="rv-lab-study__intro">
        <div className="rv-lab-study__labels">
          <StatusLabel tone={study.role === 'Primary study' ? 'brand' : 'neutral'}>{study.role}</StatusLabel>
          <StatusLabel tone={data.kind === 'ready' && group ? 'success' : 'neutral'}>
            {studyStatus(study, data)}
          </StatusLabel>
        </div>
        <p className="rv-lab-study__question">{study.question}</p>
      </div>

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
            <ul className="rv-lab-models">
              {entries.map((entry) => (
                <li key={entry.model.id}>
                  {entry.model.name} · {entry.run ? 'Result published' : 'No published result'}
                </li>
              ))}
            </ul>
          )}
        </Card>

        <Card as="aside" tone="muted" className="rv-lab-main__side" aria-labelledby={`${headingId}-about`}>
          <CardHeader titleId={`${headingId}-about`} title="About this comparison" headingLevel={3} />
          <dl className="rv-lab-facts">
            <div>
              <dt>Models</dt>
              <dd>{study.models.map((m) => m.name).join(' · ')}</dd>
            </div>
            <div>
              <dt>Evaluation</dt>
              <dd>{study.protocol}</dd>
            </div>
          </dl>
        </Card>
      </div>
    </div>
  );
}
