import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { envelope, kimoreRun, mockBenchmarkApi, uiprmdRun } from './benchmarkFixtures';
import { renderAt } from './utils';

async function openStudy(name: RegExp) {
  await userEvent.click(await screen.findByRole('tab', { name }));
}

describe('error analysis and limitations', () => {
  it('shows per-class recall for UI-PRMD when published', async () => {
    mockBenchmarkApi(() => envelope([uiprmdRun('majority_class', 0.33), uiprmdRun('logreg', 0.7)]));
    renderAt('/research');
    await openStudy(/ui-prmd/i);
    const table = await screen.findByRole('table', { name: /per-class recall by model/i });
    const row = within(table).getByRole('rowheader', { name: 'Logistic regression' }).closest('tr')!;
    expect(within(row).getByText('0.70')).toBeInTheDocument();
    expect(within(row).getByText('0.40')).toBeInTheDocument();
  });

  it('shows the KIMORE error profile only from reported fields', async () => {
    mockBenchmarkApi(() =>
      envelope([
        kimoreRun('ridge', 3, { metrics: { mae: 3, rmse: 4, mean_signed_error: -0.5 } }),
        kimoreRun('train_fold_mean', 4, { metrics: { mae: 4 } }),
      ]),
    );
    renderAt('/research');
    const table = await screen.findByRole('table', { name: /error profile by model/i });
    expect(within(table).getAllByRole('row')).toHaveLength(2);
    expect(within(table).getByText('-0.50')).toBeInTheDocument();
  });

  it('says plainly which analyses are not published', async () => {
    mockBenchmarkApi(() => envelope([kimoreRun('ridge', 3)]));
    renderAt('/research');
    expect(await screen.findByText(/residual distributions stay offline/i)).toBeInTheDocument();
    expect(screen.queryByRole('table', { name: /confusion/i })).not.toBeInTheDocument();
  });

  it('keeps study limitations separate from recorded run limitations', async () => {
    mockBenchmarkApi(() => envelope([kimoreRun('ridge', 3)]));
    renderAt('/research');
    await userEvent.click(await screen.findByRole('tab', { name: 'Limitations' }));
    const known = screen.getByRole('region', { name: 'Known before any result' });
    expect(within(known).getByText(/not validated for clinical use/i)).toBeInTheDocument();
    const recorded = screen.getByRole('region', { name: 'Recorded with published runs' });
    expect(within(recorded).getByText(/test fixture only/i)).toBeInTheDocument();
  });

  it('avoids clinical claims in study copy', async () => {
    mockBenchmarkApi(() => envelope([]));
    const { container } = renderAt('/research');
    await screen.findAllByText(/no published results yet/i);
    await userEvent.click(screen.getByRole('tab', { name: 'Methodology' }));
    const text = container.textContent ?? '';
    for (const forbidden of [/recovery score/i, /patient accuracy/i, /\bsafe\b/i, /diagnos/i, /\bAPI\b/]) {
      expect(text).not.toMatch(forbidden);
    }
    expect(text).toMatch(/not validated for clinical use/i);
  });
});

it('renders SYNTHETIC counts by actual row with support and rejects partial matrices', async () => {
  const run = uiprmdRun('logreg', 0.55);
  Object.assign(run.metrics, { confusion_00: 14, confusion_01: 6, confusion_10: 12, confusion_11: 8 });
  mockBenchmarkApi(() => envelope([run, uiprmdRun('cnn1d', 0.5, { metrics: { confusion_00: 5 } })]));
  renderAt('/research');
  expect(await screen.findByText(/Permission and recording-level/i)).toBeInTheDocument();
  await openStudy(/ui-prmd/i);
  const table = await screen.findByRole('table', { name: /confusion matrix/i });
  expect(within(table).getAllByText('20')).toHaveLength(2);
  expect(within(table).getByRole('row', { name: 'Suboptimal 12 8 20' })).toBeInTheDocument();
});
