/** Internal presentation inputs only: an approved shared Analysis adapter is pending. */
export interface EvidenceEntry {
  readonly id: string;
  readonly source: 'MEASURED' | 'FUZZY_RULE' | 'LEARNED_ESTIMATE' | 'HUMAN_NOTE';
  readonly label: string;
  readonly text: string | null;
  readonly version: string;
  readonly uncertainty: string;
  readonly refs: readonly { label: string; resolved: boolean }[];
}

export function EvidencePanel({
  entries,
  liveModelEnabled = false,
}: {
  entries: readonly EvidenceEntry[];
  liveModelEnabled?: boolean;
}) {
  return (
    <section aria-label="Feedback sources">
      {!entries.length && <p>No feedback available.</p>}
      {entries
        .filter((entry) => entry.source !== 'LEARNED_ESTIMATE' || liveModelEnabled)
        .map((entry) => (
          <article key={entry.id}>
            <h3>{entry.label}</h3>
            <p>
              Source: {entry.source} — {entry.version || 'Version unavailable'}
            </p>
            <p>{entry.text ?? 'Unavailable'}</p>
            <p>{entry.uncertainty}</p>
            <ul>
              {entry.refs.map((ref, index) => (
                <li key={index}>
                  {ref.label}
                  {!ref.resolved && ' — Source unavailable'}
                </li>
              ))}
            </ul>
          </article>
        ))}
    </section>
  );
}

export interface SuppliedDifference {
  readonly referenceId: number;
  readonly attemptId: number;
  readonly referenceMs: number;
  readonly attemptMs: number;
  readonly signedDegrees: number | null;
}

/** Text/table alternative with phase selection; never calculates geometry from points. */
export function DifferenceTable({
  rows,
  onSelect,
}: {
  rows: readonly SuppliedDifference[];
  onSelect?: (index: number) => void;
}) {
  return (
    <table>
      <caption>Supplied angle differences (attempt minus reference), degrees</caption>
      <thead>
        <tr>
          <th>Phase step</th>
          <th>Reference time (s)</th>
          <th>Attempt time (s)</th>
          <th>Difference (deg)</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((row, i) => (
          <tr key={i}>
            <td>
              {onSelect ? (
                <button type="button" onClick={() => onSelect(i)}>
                  Select step {i + 1}
                </button>
              ) : (
                i + 1
              )}
            </td>
            <td>{Number.isFinite(row.referenceMs) ? (row.referenceMs / 1000).toFixed(3) : 'Unavailable'}</td>
            <td>{Number.isFinite(row.attemptMs) ? (row.attemptMs / 1000).toFixed(3) : 'Unavailable'}</td>
            <td>
              {row.signedDegrees !== null && Number.isFinite(row.signedDegrees)
                ? row.signedDegrees.toFixed(2)
                : 'Unavailable'}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
