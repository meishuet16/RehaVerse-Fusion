import type { ComparisonGroup, ModelEntry } from '../model/groups';
import { sharedCoverage } from '../model/groups';
import type { StudyDefinition } from '../model/studies';

const NOT_VERIFIED = 'Not yet verified';

interface StudyContextProps {
  study: StudyDefinition;
  group: ComparisonGroup | null;
  entries: ModelEntry[];
  /** False while results are loading or unavailable: nothing is claimed then. */
  known: boolean;
}

/** Four facts about the study: dataset, evaluated coverage, protocol and models with results. */
export function StudyContext({ study, group, entries, known }: StudyContextProps) {
  const planned = study.models.length;
  const withResult = entries.filter((e) => e.run && study.models.some((m) => m.id === e.model.id)).length;
  const coverage = sharedCoverage(group);

  const items = [
    {
      term: 'Dataset',
      value: study.datasetDetail,
      note: group ? `Version ${group.datasetVersion}` : 'Version not yet verified',
    },
    {
      term: 'Evaluated on',
      value: coverage ?? NOT_VERIFIED,
      note: coverage ? 'Held-out recordings, all folds' : 'Shown once results are published',
    },
    {
      term: 'Protocol',
      value: 'Five subject-grouped folds',
      note: group ? group.splitId : 'Fixed before any result',
    },
    {
      term: 'Models with results',
      value: known ? `${withResult} of ${planned} planned` : NOT_VERIFIED,
      note: known && withResult === 0 ? 'Nothing published yet' : 'One run per model',
    },
  ];

  return (
    <dl className="rv-lab-context" aria-label={`${study.shortName} study context`}>
      {items.map((item) => (
        <div key={item.term} className="rv-lab-context__item">
          <dt>{item.term}</dt>
          <dd>
            <span className="rv-lab-context__value">{item.value}</span>
            <span className="rv-lab-context__note">{item.note}</span>
          </dd>
        </div>
      ))}
    </dl>
  );
}
