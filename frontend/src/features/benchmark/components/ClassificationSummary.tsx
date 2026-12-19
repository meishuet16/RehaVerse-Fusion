import type { ComparisonRow } from '../model/comparison';

function precision(hits: number, errors: number) {
  return hits + errors ? (hits / (hits + errors)).toFixed(2) : '0.00';
}

/** Rows are actual labels. Precision divides by column totals, matching ml/evaluation/classification.py. */
export function ClassificationSummary({ rows }: { rows: ComparisonRow[] }) {
  return (
    <section aria-label="Accuracy and precision">
      <h3 className="rv-study-details__subhead">Accuracy and precision</h3>
      <p className="rv-lab-muted">
        Accuracy counts all correct decisions. Precision measures how often a predicted label was right. A
        never-predicted label scores zero by convention.
      </p>
      <div className="rv-class-grid">
        {rows.map(({ entry }) => {
          if (!entry.run) return null;
          const {
            confusion_00: tn,
            confusion_01: fp,
            confusion_10: fn,
            confusion_11: tp,
          } = entry.run.metrics;
          const total = tn + fp + fn + tp;
          return (
            <article key={entry.model.id}>
              <h4>{entry.model.name}</h4>
              {total > 0 ? (
                <>
                  <dl>
                    <div>
                      <dt>Accuracy</dt>
                      <dd>{(((tn + tp) / total) * 100).toFixed(1)}%</dd>
                    </div>
                    <div>
                      <dt>Precision · correct</dt>
                      <dd>{precision(tn, fn)}</dd>
                    </div>
                    <div>
                      <dt>Precision · suboptimal</dt>
                      <dd>{precision(tp, fp)}</dd>
                    </div>
                  </dl>
                  <p>
                    {fp} false flags · {fn} missed suboptimal
                  </p>
                </>
              ) : (
                <p>Not reported without confusion counts.</p>
              )}
            </article>
          );
        })}
      </div>
    </section>
  );
}
