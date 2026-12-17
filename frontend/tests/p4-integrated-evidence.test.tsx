import { render, screen } from '@testing-library/react';
import { expect, it } from 'vitest';
import supplied from '../../docs/replay/evidence/P4_PHASE10_4_INTEGRATED.json';
import { integratedEvidence } from '../src/features/replay/lib/integratedEvidence';
import type { IntegratedEvidence } from '../src/features/replay/lib/integratedEvidence';
import { EvidencePanel } from '../src/features/replay/components/EvidencePanel';
it('presents actual executed P3/P4 values and fired rules without recomputing geometry', () => {
  const rows = integratedEvidence(supplied as IntegratedEvidence);
  expect(rows[0].measurement?.value).toBeCloseTo(6.75);
  expect(rows[3].measurement?.value).toBeCloseTo(1500);
  expect(rows[4].fuzzy?.priority).toBe('MEDIUM');
  render(<EvidencePanel entries={rows} />);
  expect(screen.getByText(/Review priority: Medium/)).toBeInTheDocument();
  expect(screen.getByText(/Rule R003/)).toBeInTheDocument();
});
it('preserves unavailable pause and priority without manufacturing zero or LOW', () => {
  const value = {
    ...supplied,
    pause: { ...supplied.pause, duration_ms: null },
    fuzzy: { ...supplied.fuzzy, priority: null, reason_codes: ['PAUSE_UNAVAILABLE'], fired_rules: [] },
  };
  const rows = integratedEvidence(value as IntegratedEvidence);
  expect(rows[3].measurement?.value).toBeNull();
  expect(rows[4].fuzzy?.priority).toBeNull();
});
