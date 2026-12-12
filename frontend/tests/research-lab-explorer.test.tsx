import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import type { BenchmarkRun } from '../src/shared/types/contracts';
import { envelope, json, kimoreRun, mockBenchmarkApi } from './benchmarkFixtures';
import { renderAt } from './utils';

const runs = [
  kimoreRun('train_fold_mean', 4.1),
  kimoreRun('ridge', 3.4),
  kimoreRun('cnn1d', 3.9, { run_id: 'other/cnn1d', split_id: 'kimore_other_split_v2' }),
];

function detailFrom(list: BenchmarkRun[]) {
  return (id: string) => {
    const run = list.find((r) => r.run_id === id);
    return run ? envelope(run) : json({ error: { code: 'NOT_FOUND', message: 'x' }, request_id: 'r' }, 404);
  };
}

async function explorer() {
  return screen.findByRole('region', { name: 'Published runs' });
}

describe('experiment explorer', () => {
  it('lists every run of the study and filters by model and group', async () => {
    mockBenchmarkApi(() => envelope(runs), detailFrom(runs));
    renderAt('/research');
    const table = await explorer();
    expect(within(table).getAllByRole('row')).toHaveLength(4);
    await userEvent.selectOptions(screen.getByRole('combobox', { name: 'Model' }), 'ridge');
    expect(within(await explorer()).getAllByRole('row')).toHaveLength(2);
    expect(screen.getByText('1 of 3 shown')).toBeInTheDocument();
  });

  it('offers to clear filters when nothing matches', async () => {
    mockBenchmarkApi(() => envelope(runs), detailFrom(runs));
    renderAt('/research');
    await explorer();
    await userEvent.selectOptions(screen.getByRole('combobox', { name: 'Model' }), 'cnn1d');
    const groups = screen.getAllByRole('combobox', { name: 'Comparison group' }).at(-1)!;
    await userEvent.selectOptions(
      groups,
      within(groups).getByRole('option', { name: /kimore_ex1_subject5fold_v1/ }),
    );
    expect(screen.getByText('No runs match these filters.')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Clear filters' }));
    expect(within(await explorer()).getAllByRole('row')).toHaveLength(4);
  });

  it('opens a run record from its detail route', async () => {
    mockBenchmarkApi(() => envelope(runs), detailFrom(runs));
    renderAt('/research');
    await explorer();
    await userEvent.click(screen.getByRole('button', { name: /details for ridge regression/i }));
    const dialog = await screen.findByRole('dialog', { name: 'Ridge regression' });
    expect(await within(dialog).findByText('Mean absolute error')).toBeInTheDocument();
    expect(within(dialog).getByText('2.90–3.90')).toBeInTheDocument();
    expect(within(dialog).getByText('docs/experiments/kimore_fixture__ridge/')).toBeInTheDocument();
    expect(within(dialog).getByText(/test fixture only/i)).toBeInTheDocument();
    expect(within(dialog).queryByText(/C:\\|\/home\//)).not.toBeInTheDocument();
  });

  it('ignores a stale detail response after the selection changes', async () => {
    let releaseSlow: (r: Response) => void = () => {};
    const slow = new Promise<Response>((resolve) => (releaseSlow = resolve));
    mockBenchmarkApi(
      () => envelope(runs),
      (id) => (id === 'kimore_fixture/train_fold_mean' ? slow : envelope(runs.find((r) => r.run_id === id))),
    );
    renderAt('/research');
    await explorer();
    await userEvent.click(screen.getByRole('button', { name: /details for training-fold mean/i }));
    await userEvent.click(screen.getByRole('button', { name: 'Close' }));
    await userEvent.click(screen.getByRole('button', { name: /details for ridge regression/i }));
    const dialog = await screen.findByRole('dialog', { name: 'Ridge regression' });
    releaseSlow(envelope(runs[0]));
    await new Promise((r) => setTimeout(r, 0));
    expect(within(dialog).getByText('docs/experiments/kimore_fixture__ridge/')).toBeInTheDocument();
    expect(screen.queryByRole('dialog', { name: 'Training-fold mean' })).not.toBeInTheDocument();
  });

  it('shows a retryable error when a run record cannot be loaded', async () => {
    let fail = true;
    mockBenchmarkApi(
      () => envelope(runs),
      (id) =>
        fail
          ? json({ error: { code: 'NOT_FOUND', message: 'x' }, request_id: 'r' }, 404)
          : envelope(runs.find((r) => r.run_id === id)),
    );
    renderAt('/research');
    await explorer();
    await userEvent.click(screen.getByRole('button', { name: /details for ridge regression/i }));
    expect(await screen.findByText(/details could not be loaded/i)).toBeInTheDocument();
    fail = false;
    await userEvent.click(screen.getByRole('button', { name: /try again/i }));
    expect(await screen.findByRole('dialog', { name: 'Ridge regression' })).toBeInTheDocument();
  });
});
