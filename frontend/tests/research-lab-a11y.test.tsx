import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { envelope, kimoreRun, mockBenchmarkApi } from './benchmarkFixtures';
import { renderAt } from './utils';

const runs = [kimoreRun('train_fold_mean', 4.1), kimoreRun('ridge', 3.4)];

describe('research lab accessibility', () => {
  it('uses one page heading and labelled study sections', async () => {
    mockBenchmarkApi(
      () => envelope(runs),
      (id) => envelope(runs.find((r) => r.run_id === id)),
    );
    renderAt('/research');
    await screen.findByRole('region', { name: 'Published runs' });
    expect(screen.getAllByRole('heading', { level: 1 })).toHaveLength(1);
    for (const name of ['Model comparison', 'Experiment explorer', 'Study details']) {
      expect(screen.getByRole('heading', { name })).toBeInTheDocument();
    }
  });

  it('chart and table views are toggle buttons reachable by keyboard', async () => {
    mockBenchmarkApi(() => envelope(runs));
    renderAt('/research');
    const table = await screen.findByRole('button', { name: 'Table' });
    expect(table).toHaveAttribute('aria-pressed', 'false');
    table.focus();
    await userEvent.keyboard('{Enter}');
    expect(table).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByRole('table', { name: /mean absolute error/i })).toBeInTheDocument();
  });

  it('opens and closes run details by keyboard', async () => {
    mockBenchmarkApi(
      () => envelope(runs),
      (id) => envelope(runs.find((r) => r.run_id === id)),
    );
    renderAt('/research');
    await screen.findByRole('region', { name: 'Published runs' });
    const trigger = screen.getByRole('button', { name: /details for ridge regression/i });
    trigger.focus();
    await userEvent.keyboard('{Enter}');
    const dialog = await screen.findByRole('dialog', { name: 'Ridge regression' });
    await within(dialog).findByText('Mean absolute error');
    await userEvent.click(within(dialog).getByRole('button', { name: 'Close' }));
    // Native <dialog> focus return is browser behaviour (checked in the browser); jsdom does not implement it.
    expect(screen.queryByRole('dialog', { name: 'Ridge regression' })).not.toBeInTheDocument();
  });

  it('marks the best observed result in text, not colour alone', async () => {
    mockBenchmarkApi(() => envelope(runs));
    renderAt('/research');
    expect(await screen.findByText('Lowest observed')).toBeInTheDocument();
    expect(screen.getAllByText(/lower is better/i).length).toBeGreaterThan(0);
  });
});
