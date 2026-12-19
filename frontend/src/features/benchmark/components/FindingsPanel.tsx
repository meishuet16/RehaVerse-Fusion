import { Equal, TrendingDown, TrendingUp } from 'lucide-react';
import { Card, CardHeader } from '../../../shared/components';
import { pairedFindings, type ComparisonRow } from '../model/comparison';
import type { StudyDefinition } from '../model/studies';

interface FindingsPanelProps {
  study: StudyDefinition;
  rows: ComparisonRow[];
  hasResults: boolean;
}

const ICONS = { better: TrendingUp, worse: TrendingDown, same: Equal };

/** Observed differences within one comparison group, stated with direction and units; no significance claims. */
export function FindingsPanel({ study, rows, hasResults }: FindingsPanelProps) {
  const metric = study.primaryMetric;
  const findings = pairedFindings(rows, metric);
  const baseline = rows.find((r) => r.isBaseline);
  const notPublished = rows
    .filter((r) => !r.reading && r.entry.runs.length === 0)
    .map((r) => r.entry.model.name);
  const repeated = rows.filter((r) => r.entry.runs.length > 1).map((r) => r.entry.model.name);
  const headingId = `lab-${study.id}-findings`;

  return (
    <Card as="aside" tone="muted" className="rv-lab-main__side" aria-labelledby={headingId}>
      <CardHeader
        titleId={headingId}
        title={hasResults ? 'Paired model comparisons' : 'About this comparison'}
        headingLevel={3}
      />

      {hasResults && (
        <div className="rv-lab-findings">
          {findings.length > 0 ? (
            <ul className="rv-lab-findings__list">
              {findings.map((f) => {
                const Icon = ICONS[f.tone];
                return (
                  <li key={f.model + f.text} className={`rv-lab-finding rv-lab-finding--${f.tone}`}>
                    <Icon aria-hidden="true" />
                    <p>
                      <strong>{f.model}.</strong> {f.text}
                    </p>
                  </li>
                );
              })}
            </ul>
          ) : (
            <p className="rv-lab-findings__note">
              {baseline?.reading
                ? 'No other model has a comparable result yet, so there is nothing to compare with the baseline.'
                : `The ${study.models[0].name.toLowerCase()} baseline has no comparable result, so differences are not stated.`}
            </p>
          )}
          {notPublished.length > 0 && (
            <p className="rv-lab-findings__note">Not yet published: {notPublished.join(', ')}.</p>
          )}
          {repeated.length > 0 && (
            <p className="rv-lab-findings__note">
              {repeated.join(', ')} {repeated.length === 1 ? 'has' : 'have'} more than one run in this group
              and {repeated.length === 1 ? 'is' : 'are'} not plotted. All runs are listed in the experiment
              explorer.
            </p>
          )}
          <p className="rv-lab-findings__footnote">
            Each difference uses the same held-out recordings. Paired confidence intervals are unavailable.
            Individual model intervals cannot establish significance.
          </p>
        </div>
      )}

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
  );
}
