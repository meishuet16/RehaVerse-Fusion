import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { axisTicks, baselineFindings, comparisonRows } from '../src/features/benchmark/model/comparison';
import { modelEntries, groupRuns } from '../src/features/benchmark/model/groups';
import { STUDIES } from '../src/features/benchmark/model/studies';
import { envelope, kimoreRun, mockBenchmarkApi, uiprmdRun } from './benchmarkFixtures';
import { renderAt } from './utils';

const [KIMORE, UIPRMD] = STUDIES;

function rowsFor(runs: ReturnType<typeof kimoreRun>[], study = KIMORE) {
  const group = groupRuns(runs, study.id)[0] ?? null;
  return comparisonRows(modelEntries(group, study), study, study.primaryMetric);
}

describe('comparison logic', () => {
  it('marks the lowest MAE as best for regression', () => {
    const rows = rowsFor([kimoreRun('train_fold_mean', 4), kimoreRun('ridge', 3), kimoreRun('cnn1d', 3.5)]);
    expect(rows.find((r) => r.isBest)?.entry.model.id).toBe('ridge');
  });

  it('marks the highest Macro-F1 as best for classification', () => {
    const rows = rowsFor([uiprmdRun('majority_class', 0.33), uiprmdRun('logreg', 0.6)], UIPRMD);
    expect(rows.find((r) => r.isBest)?.entry.model.id).toBe('logreg');
  });

  it('describes a model that is worse than the baseline plainly', () => {
    const rows = rowsFor([kimoreRun('train_fold_mean', 3), kimoreRun('cnn1d', 4)]);
    const [finding] = baselineFindings(rows, KIMORE.primaryMetric);
    expect(finding.tone).toBe('worse');
    expect(finding.text).toMatch(/MAE 1\.00 TS points higher than the training-fold mean \(worse\)/);
  });

  it('marks no best model on a tie or with a single result', () => {
    expect(rowsFor([kimoreRun('ridge', 3)]).some((r) => r.isBest)).toBe(false);
    expect(rowsFor([kimoreRun('ridge', 3), kimoreRun('cnn1d', 3)]).some((r) => r.isBest)).toBe(false);
  });

  it('does not plot a model with more than one run in a group', () => {
    const rows = rowsFor([
      kimoreRun('ridge', 3, { run_id: 'a/ridge' }),
      kimoreRun('ridge', 2, { run_id: 'b/ridge' }),
    ]);
    const ridge = rows.find((r) => r.entry.model.id === 'ridge')!;
    expect(ridge.reading).toBeNull();
    expect(ridge.entry.runs).toHaveLength(2);
  });

  it('starts axes at zero and fixes bounded scores to 0–1', () => {
    expect(axisTicks(4.6, null)[0]).toBe(0);
    expect(axisTicks(4.6, null).at(-1)).toBeGreaterThanOrEqual(4.6);
    expect(axisTicks(0.7, 1)).toEqual([0, 0.25, 0.5, 0.75, 1]);
  });
});

describe('model comparison view', () => {
  it('renders values, intervals, missing models and direction', async () => {
    mockBenchmarkApi(() => envelope([kimoreRun('train_fold_mean', 4.1), kimoreRun('ridge', 3.4)]));
    renderAt('/research');
    const figure = await screen.findByRole('figure', { name: /kimore: mean absolute error/i });
    expect(within(figure).getByText('3.40')).toBeInTheDocument();
    expect(within(figure).getByText('95% CI 2.90–3.90')).toBeInTheDocument();
    expect(within(figure).getByText('No published result')).toBeInTheDocument();
    expect(within(figure).getByText('Lower is better')).toBeInTheDocument();
    expect(within(figure).getByText('Lowest observed')).toBeInTheDocument();
    expect(
      screen.getByText(/mae 0\.70 ts points lower than the training-fold mean \(better\)/i),
    ).toBeInTheDocument();
    expect(screen.getByText(/not yet published: 1d cnn/i)).toBeInTheDocument();
  });

  it('shows a metric that is missing as not reported, never as zero', async () => {
    mockBenchmarkApi(() => envelope([kimoreRun('ridge', 3, { metrics: { rmse: 4 } })]));
    renderAt('/research');
    const figure = await screen.findByRole('figure');
    expect(within(figure).getByText('Metric not reported')).toBeInTheDocument();
    expect(within(figure).queryByText('0.00')).not.toBeInTheDocument();
  });

  it('offers an accessible table with the same numbers', async () => {
    mockBenchmarkApi(() => envelope([kimoreRun('train_fold_mean', 4.1), kimoreRun('ridge', 3.4)]));
    renderAt('/research');
    await userEvent.click(await screen.findByRole('button', { name: 'Table' }));
    const table = screen.getByRole('table', { name: /kimore: mean absolute error/i });
    const ridge = within(table)
      .getByRole('rowheader', { name: /ridge regression/i })
      .closest('tr')!;
    expect(within(ridge).getByText('3.40')).toBeInTheDocument();
    expect(within(ridge).getByText('2.90–3.90')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Table' })).toHaveAttribute('aria-pressed', 'true');
  });

  it('keeps incompatible runs in separate comparison groups', async () => {
    mockBenchmarkApi(() =>
      envelope([
        kimoreRun('ridge', 3.4),
        kimoreRun('cnn1d', 2.0, { run_id: 'other/cnn1d', split_id: 'kimore_other_split_v2' }),
      ]),
    );
    renderAt('/research');
    const select = await screen.findByRole('combobox', { name: /comparison group/i });
    const figure = screen.getByRole('figure');
    expect(within(figure).getByText('3.40')).toBeInTheDocument();
    expect(within(figure).queryByText('2.00')).not.toBeInTheDocument();
    await userEvent.selectOptions(
      select,
      within(select).getByRole('option', { name: /kimore_other_split_v2/ }),
    );
    expect(within(screen.getByRole('figure')).getByText('2.00')).toBeInTheDocument();
    expect(within(screen.getByRole('figure')).queryByText('3.40')).not.toBeInTheDocument();
  });

  it('never puts the two studies on one axis', async () => {
    mockBenchmarkApi(() => envelope([kimoreRun('ridge', 3.4), uiprmdRun('logreg', 0.6)]));
    renderAt('/research');
    const figure = await screen.findByRole('figure');
    expect(within(figure).queryByText('0.60')).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole('tab', { name: /ui-prmd/i }));
    const f1 = screen.getByRole('figure', { name: /ui-prmd: macro-f1/i });
    expect(within(f1).getByText('0.60')).toBeInTheDocument();
    expect(within(f1).queryByText('3.40')).not.toBeInTheDocument();
    expect(within(f1).getByText('Higher is better')).toBeInTheDocument();
  });
});
