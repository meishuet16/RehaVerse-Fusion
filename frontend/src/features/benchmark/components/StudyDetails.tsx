import { ClassificationSummary } from './ClassificationSummary';
import { useState } from 'react';
import { Card, Tabs } from '../../../shared/components';
import type { BenchmarkRun } from '../../../shared/types/contracts';
import { readMetric, type ComparisonRow } from '../model/comparison';
import { formatMetric, type StudyDefinition } from '../model/studies';
import { GENERAL_LIMITATIONS, METHOD_NOTES, STUDY_LIMITATIONS } from '../model/studyNotes';

interface StudyDetailsProps {
  study: StudyDefinition;
  rows: ComparisonRow[];
  /** Runs of this study that are shown (any group); empty when nothing is published. */
  runs: BenchmarkRun[];
}

const NOT_PUBLISHED =
  'Fold details and residual distributions stay offline. Only verified aggregate counts can appear here.';

function pct(value: number): string {
  return `${Math.min(100, Math.max(0, value * 100))}%`;
}

function RecallBreakdown({ study, rows }: { study: StudyDefinition; rows: ComparisonRow[] }) {
  const measured = rows.filter((row) =>
    study.recallMetrics.some((m) => readMetric(row.entry.run, m.key) !== null),
  );
  if (measured.length === 0) {
    return <p className="rv-lab-muted">Per-class recall has not been published for these runs.</p>;
  }
  return (
    <div className="rv-recall">
      <p className="rv-lab-muted">
        Recall is the share of each true class that a model labels correctly (0 to 1, higher is better). A
        model can reach a moderate Macro-F1 by favouring one class; this view shows where. Parentheses show
        participant-cluster 95% confidence intervals when available.
      </p>
      <table className="rv-lab-table rv-recall__table">
        <caption className="rv-visually-hidden">Per-class recall by model</caption>
        <thead>
          <tr>
            <th scope="col">Model</th>
            {study.recallMetrics.map((m) => (
              <th key={m.key} scope="col">
                {m.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {measured.map((row) => (
            <tr key={row.entry.model.id}>
              <th scope="row">{row.entry.model.name}</th>
              {study.recallMetrics.map((m) => {
                const r = readMetric(row.entry.run, m.key);
                return (
                  <td key={m.key}>
                    {r ? (
                      <div className="rv-recall__cell">
                        <span className="rv-recall__track" aria-hidden="true">
                          <span className="rv-recall__fill" style={{ width: pct(r.value) }} />
                        </span>
                        <span className="rv-recall__value">
                          {r.value.toFixed(2)}
                          {r.lower !== undefined && r.upper !== undefined && (
                            <span className="rv-recall__ci">
                              {' '}
                              ({r.lower.toFixed(2)}–{r.upper.toFixed(2)})
                            </span>
                          )}
                        </span>
                      </div>
                    ) : (
                      'Not reported'
                    )}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function ConfusionTables({ rows }: { rows: ComparisonRow[] }) {
  const matrices = rows.flatMap(({ entry }) => {
    const m = entry.run?.metrics;
    if (!m || m.confusion_00 === undefined) return [];
    return [
      <table key={entry.model.id} className="rv-lab-table rv-matrix">
        <caption>Confusion matrix · {entry.model.name}</caption>
        <thead>
          <tr>
            <th scope="col">Actual</th>
            <th scope="col">Pred. 0</th>
            <th scope="col">Pred. 1</th>
            <th scope="col">Support</th>
          </tr>
        </thead>
        <tbody>
          {['Correct', 'Suboptimal'].map((label, i) => {
            const a = m['confusion_' + i + '0'],
              b = m['confusion_' + i + '1'];
            return (
              <tr key={label}>
                <th scope="row">{label}</th>
                <td>{a}</td>
                <td>{b}</td>
                <td>{a + b}</td>
              </tr>
            );
          })}
        </tbody>
      </table>,
    ];
  });
  return matrices.length ? (
    <>
      <p className="rv-lab-muted">
        Rows show actual labels. Predicted columns use 0 for correct and 1 for suboptimal. Support is the
        number of recordings in each row.
      </p>
      {matrices}
    </>
  ) : (
    <p className="rv-lab-muted">Confusion counts unavailable for this comparison.</p>
  );
}

function ErrorProfile({ study, rows }: { study: StudyDefinition; rows: ComparisonRow[] }) {
  const measured = rows.filter(
    (row) =>
      row.entry.run &&
      (row.entry.run.metrics.rmse !== undefined || row.entry.run.metrics.mean_signed_error !== undefined),
  );
  if (measured.length === 0) {
    return <p className="rv-lab-muted">No error profile beyond MAE has been published for these runs.</p>;
  }
  const metric = study.primaryMetric;
  return (
    <div className="rv-recall">
      <p className="rv-lab-muted">
        RMSE weights large errors more than MAE, so a wide gap between them points to a few large misses. Mean
        signed error shows bias: above zero means scores were overestimated on average.
      </p>
      <table className="rv-lab-table">
        <caption className="rv-visually-hidden">Error profile by model, in {metric.unit}</caption>
        <thead>
          <tr>
            <th scope="col">Model</th>
            <th scope="col">MAE</th>
            <th scope="col">RMSE</th>
            <th scope="col">Mean signed error</th>
          </tr>
        </thead>
        <tbody>
          {measured.map((row) => {
            const m = row.entry.run!.metrics;
            return (
              <tr key={row.entry.model.id}>
                <th scope="row">{row.entry.model.name}</th>
                <td>{formatMetric(metric, m.mae)}</td>
                <td>{formatMetric(metric, m.rmse)}</td>
                <td>{formatMetric(metric, m.mean_signed_error)}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

/** Supported error analysis, methodology and limitations, behind tabs instead of long prose. */
export function StudyDetails({ study, rows, runs }: StudyDetailsProps) {
  const [tab, setTab] = useState('errors');
  const hasResults = runs.length > 0;
  const recorded = [...new Set(runs.flatMap((run) => run.limitations))];
  const headingId = `lab-${study.id}-details`;

  return (
    <Card aria-labelledby={headingId}>
      <h2 id={headingId} className="rv-card__title rv-study-details__title">
        Study details
      </h2>
      <Tabs
        label={`${study.shortName} study details`}
        value={tab}
        onChange={setTab}
        items={[
          {
            id: 'errors',
            label: 'Error analysis',
            content: (
              <div className="rv-study-details__panel">
                {hasResults ? (
                  study.recallMetrics.length > 0 ? (
                    <>
                      <ClassificationSummary rows={rows} />
                      <RecallBreakdown study={study} rows={rows} />
                      <ConfusionTables rows={rows} />
                    </>
                  ) : (
                    <ErrorProfile study={study} rows={rows} />
                  )
                ) : (
                  <p className="rv-lab-muted">Error analysis appears once results are published.</p>
                )}
                <p className="rv-study-details__note">{NOT_PUBLISHED}</p>
              </div>
            ),
          },
          {
            id: 'method',
            label: 'Methodology',
            content: (
              <dl className="rv-study-details__list">
                <div>
                  <dt>Dataset source</dt>
                  <dd>
                    {study.id === 'UIPRMD_M07_BINARY' ? (
                      <a href="https://zenodo.org/records/23104965">UI-PRMD · Zenodo 23104965 · PDDL 1.0</a>
                    ) : (
                      <a href="https://doi.org/10.1109/TNSRE.2019.2923060">KIMORE · Capecci et al. (2019)</a>
                    )}
                  </dd>
                </div>
                {METHOD_NOTES.map((note) => (
                  <div key={note.term}>
                    <dt>{note.term}</dt>
                    <dd>{note.text}</dd>
                  </div>
                ))}
              </dl>
            ),
          },
          {
            id: 'limits',
            label: 'Limitations',
            content: (
              <div className="rv-study-details__panel">
                <section aria-labelledby={`${headingId}-known`}>
                  <h3 id={`${headingId}-known`} className="rv-study-details__subhead">
                    Known before any result
                  </h3>
                  <ul className="rv-study-details__bullets">
                    {[...STUDY_LIMITATIONS[study.id], ...GENERAL_LIMITATIONS].map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                </section>
                {recorded.length > 0 && (
                  <section aria-labelledby={`${headingId}-recorded`}>
                    <h3 id={`${headingId}-recorded`} className="rv-study-details__subhead">
                      Recorded with published runs
                    </h3>
                    <ul className="rv-study-details__bullets">
                      {recorded.map((item) => (
                        <li key={item}>{item}</li>
                      ))}
                    </ul>
                  </section>
                )}
              </div>
            ),
          },
        ]}
      />
    </Card>
  );
}
