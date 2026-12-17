import type { EvidenceEntry } from '../components/EvidencePanel';

/** Provisional P3/P4 presentation input, not a public response schema or fetcher. */
export interface IntegratedEvidence {
  features: {
    range_deficit_deg: number | null;
    trunk_lean_deg: number | null;
    trunk_lean_difference_deg: number | null;
    extractor_version: string;
    uncertainty: string;
  };
  pause: { duration_ms: number | null; algorithm_version: string; reason_codes: readonly string[] };
  fuzzy: {
    priority: 'LOW' | 'MEDIUM' | 'HIGH' | null;
    rule_version: string;
    reason_codes: readonly string[];
    fired_rules: readonly { rule_id: string; strength: number; antecedents: readonly string[] }[];
  };
}
export function integratedEvidence(value: IntegratedEvidence): EvidenceEntry[] {
  const rows: EvidenceEntry[] = [];
  const add = (
    kind: 'range_deficit' | 'trunk_lean_absolute' | 'trunk_lean_reference_difference' | 'pause_duration',
    number: number | null,
    field: string,
    version: string,
  ) => {
    rows.push({
      id: field,
      source: 'MEASURED',
      label: field,
      text: null,
      version,
      uncertainty: value.features.uncertainty,
      measurement: { kind, value: number, unit: kind === 'pause_duration' ? 'ms' : 'deg' },
      unavailableReason: number === null ? 'Supplied component unavailable' : undefined,
      refs: [
        {
          label: field,
          resolved: false,
          target: { kind: 'integrated-component', id: field, field, version },
        },
      ],
    });
  };
  add(
    'range_deficit',
    value.features.range_deficit_deg,
    'features.range_deficit_deg',
    value.features.extractor_version,
  );
  add(
    'trunk_lean_absolute',
    value.features.trunk_lean_deg,
    'features.trunk_lean_deg',
    value.features.extractor_version,
  );
  add(
    'trunk_lean_reference_difference',
    value.features.trunk_lean_difference_deg,
    'features.trunk_lean_difference_deg',
    value.features.extractor_version,
  );
  add('pause_duration', value.pause.duration_ms, 'pause.duration_ms', value.pause.algorithm_version);
  rows.push({
    id: 'fuzzy',
    source: 'FUZZY_RULE',
    label: 'Supplied P3 review priority',
    text: null,
    version: value.fuzzy.rule_version,
    uncertainty: value.features.uncertainty,
    refs: [],
    unavailableReason: value.fuzzy.reason_codes.join('; '),
    fuzzy: {
      priority: value.fuzzy.priority,
      configVersion: value.fuzzy.rule_version,
      rules: value.fuzzy.fired_rules.map((rule) => ({
        id: rule.rule_id,
        strength: rule.strength,
        antecedents: rule.antecedents,
      })),
    },
  });
  return rows;
}
