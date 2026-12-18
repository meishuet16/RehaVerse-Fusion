import { validDifference } from '../lib/suppliedDifferences';
import type { SuppliedDifference } from '../lib/suppliedDifferences';
export type { SuppliedDifference } from '../lib/suppliedDifferences';

/** Internal presentation inputs only: an approved shared Analysis adapter is pending. */
export interface EvidenceEntry {
  readonly id: string;
  readonly source: 'MEASURED' | 'FUZZY_RULE' | 'LEARNED_ESTIMATE' | 'HUMAN_NOTE';
  readonly label: string;
  readonly text: string | null;
  readonly version: string;
  readonly uncertainty: string;
  readonly unavailableReason?: string;
  readonly refs: readonly {
    label: string;
    resolved: boolean;
    target?: { kind: string; id: string; field: string | null; version: string };
  }[];
  readonly measurement?: {
    kind: 'range_deficit' | 'trunk_lean_absolute' | 'trunk_lean_reference_difference' | 'pause_duration';
    value: number | null;
    unit: 'deg' | 'ms';
  };
  readonly fuzzy?: {
    priority: 'LOW' | 'MEDIUM' | 'HIGH' | null;
    configVersion: string;
    rules: readonly { id: string; strength: number | null; antecedents: readonly string[] }[];
  };
}

const measurementLabels = {
  range_deficit: 'Range deficit relative to reference',
  trunk_lean_absolute: 'Absolute trunk lean relative to vertical',
  trunk_lean_reference_difference: 'Trunk lean difference relative to reference',
  pause_duration: 'Original-time pause',
};

/** Internal display validator only; shared Analysis/source-ref adapter awaits approval. */
function validEvidence(entry: EvidenceEntry): boolean {
  if (
    !entry ||
    !['MEASURED', 'FUZZY_RULE', 'LEARNED_ESTIMATE', 'HUMAN_NOTE'].includes(entry.source) ||
    ![entry.id, entry.label, entry.version, entry.uncertainty].every((value) => typeof value === 'string') ||
    !entry.id.trim() ||
    (entry.unavailableReason !== undefined && typeof entry.unavailableReason !== 'string') ||
    !(entry.text === null || typeof entry.text === 'string') ||
    !Array.isArray(entry.refs) ||
    entry.refs.some(
      (ref) =>
        !ref ||
        typeof ref.label !== 'string' ||
        typeof ref.resolved !== 'boolean' ||
        (ref.target &&
          ((ref.target.field !== null &&
            (typeof ref.target.field !== 'string' || !ref.target.field.trim())) ||
            ![ref.target.kind, ref.target.id, ref.target.version].every(
              (value) => typeof value === 'string' && value.trim(),
            ))),
    )
  )
    return false;
  const measured = entry.measurement;
  if (
    measured &&
    (entry.source !== 'MEASURED' ||
      !Object.hasOwn(measurementLabels, measured.kind) ||
      measured.unit !== (measured.kind === 'pause_duration' ? 'ms' : 'deg') ||
      (measured.value !== null && !Number.isFinite(measured.value)))
  )
    return false;
  const fuzzy = entry.fuzzy;
  if (
    fuzzy &&
    (entry.source !== 'FUZZY_RULE' ||
      ![null, 'LOW', 'MEDIUM', 'HIGH'].includes(fuzzy.priority) ||
      typeof fuzzy.configVersion !== 'string' ||
      !Array.isArray(fuzzy.rules) ||
      fuzzy.rules.some(
        (rule) =>
          !rule ||
          typeof rule.id !== 'string' ||
          !(
            rule.strength === null ||
            (Number.isFinite(rule.strength) && rule.strength >= 0 && rule.strength <= 1)
          ) ||
          !Array.isArray(rule.antecedents) ||
          rule.antecedents.some((a: unknown) => typeof a !== 'string'),
      ))
  )
    return false;
  return true;
}

export function EvidencePanel({
  entries,
  liveModelEnabled = false,
  liveModelApproved = false,
}: {
  entries: readonly EvidenceEntry[];
  liveModelEnabled?: boolean;
  liveModelApproved?: boolean;
}) {
  const supplied: readonly EvidenceEntry[] = Array.isArray(entries) ? entries : [];
  const valid = supplied.filter(validEvidence);
  const visible = valid.filter(
    (entry) => entry.source !== 'LEARNED_ESTIMATE' || (liveModelEnabled && liveModelApproved),
  );
  return (
    <section aria-label="Feedback sources">
      {(!Array.isArray(entries) || valid.length !== supplied.length) && (
        <p role="alert">Some feedback unavailable: malformed evidence.</p>
      )}
      {!visible.length && <p>No feedback available.</p>}
      {visible.map((entry) => (
        <article key={entry.id}>
          <h3>{entry.label}</h3>
          <p>
            Source: {entry.source} — {entry.version || 'Version unavailable'}
          </p>
          {(entry.text !== null ||
            (!entry.measurement && !entry.fuzzy) ||
            entry.measurement?.value === null) && (
            <p>{entry.text ?? `Unavailable (${entry.unavailableReason ?? 'not supplied'})`}</p>
          )}
          {entry.measurement && (
            <p>
              {measurementLabels[entry.measurement.kind]}:{' '}
              {entry.measurement.value === null
                ? `Unavailable (${entry.unavailableReason ?? 'not measured'})`
                : `${entry.measurement.value} ${entry.measurement.unit}`}
            </p>
          )}
          {entry.fuzzy && (
            <>
              <p>
                Review priority:{' '}
                {entry.fuzzy.priority
                  ? entry.fuzzy.priority.charAt(0) + entry.fuzzy.priority.slice(1).toLowerCase()
                  : `Unavailable (${entry.unavailableReason ?? 'not inferred'})`}
              </p>
              <p>Rule configuration: {entry.fuzzy.configVersion || 'Unavailable'}</p>
              <p>Priority is for human review; it is not a safety or recovery score.</p>
              {!entry.fuzzy.rules.length && <p>No fired rules supplied.</p>}
              <ul>
                {entry.fuzzy.rules.map((rule, i) => (
                  <li key={i}>
                    Rule {rule.id}; strength{' '}
                    {rule.strength === null ? 'Unavailable' : rule.strength.toFixed(3)}; antecedents:{' '}
                    {rule.antecedents.join('; ') || 'Unavailable'}
                  </li>
                ))}
              </ul>
            </>
          )}
          <p>{entry.uncertainty || 'Uncertainty unavailable'}</p>
          <ul>
            {entry.refs.map((ref, index) => (
              <li key={index}>
                {ref.label}
                {ref.target &&
                  ` (${ref.target.kind}: ${ref.target.id}; ${ref.target.field}; ${ref.target.version})`}
                {!ref.resolved && ' — Source unavailable'}
              </li>
            ))}
          </ul>
        </article>
      ))}
    </section>
  );
}

/** Text/table alternative with phase selection; never calculates geometry from points. */
export function DifferenceTable({
  rows,
  onSelect,
  absolute = false,
}: {
  rows: readonly SuppliedDifference[];
  onSelect?: (index: number) => void;
  absolute?: boolean;
}) {
  return (
    <table>
      <caption>
        Supplied DTW-paired angle differences (
        {absolute ? 'absolute magnitude' : 'attempt minus paired reference'}), degrees
      </caption>
      <thead>
        <tr>
          <th>DTW path step</th>
          <th>Reference time (s)</th>
          <th>Attempt time (s)</th>
          <th>Difference (deg)</th>
          <th>Observation</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((row, i) => (
          <tr key={i}>
            <td>
              {onSelect ? (
                <button
                  type="button"
                  disabled={!validDifference(row) || row.signedDegrees === null}
                  onClick={() => onSelect(i)}
                >
                  Select step {i + 1}
                </button>
              ) : (
                i + 1
              )}
            </td>
            <td>{Number.isFinite(row.referenceMs) ? (row.referenceMs / 1000).toFixed(3) : 'Unavailable'}</td>
            <td>{Number.isFinite(row.attemptMs) ? (row.attemptMs / 1000).toFixed(3) : 'Unavailable'}</td>
            <td>
              {validDifference(row) && row.signedDegrees !== null
                ? (absolute ? Math.abs(row.signedDegrees) : row.signedDegrees).toFixed(2)
                : 'Unavailable'}
            </td>
            <td>{row.gapBefore ? 'Unobserved interval before this pair' : 'Supplied sample pair'}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
