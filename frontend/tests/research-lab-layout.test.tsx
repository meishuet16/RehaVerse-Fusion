import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { envelope, json, kimoreRun, mockBenchmarkApi, TEST_VERSION, uiprmdRun } from './benchmarkFixtures';
import { renderAt } from './utils';

describe('Research Lab overview and task selection', () => {
  it('switches between the two studies with the keyboard', async () => {
    mockBenchmarkApi(() => envelope([]));
    renderAt('/research');
    const kimore = await screen.findByRole('tab', { name: /kimore/i });
    expect(kimore).toHaveAttribute('aria-selected', 'true');
    expect(screen.getByText('Primary study')).toBeInTheDocument();
    kimore.focus();
    await userEvent.keyboard('{ArrowRight}');
    expect(screen.getByRole('tab', { name: /ui-prmd/i })).toHaveAttribute('aria-selected', 'true');
    expect(screen.getByText('Fallback study')).toBeInTheDocument();
    expect(screen.getByText(/macro-f1 on held-out subjects · higher is better/i)).toBeInTheDocument();
  });

  it('never claims coverage or results while they are unavailable', async () => {
    mockBenchmarkApi(() => json({ error: { code: 'NOT_FOUND', message: 'x' }, request_id: 'r' }, 404));
    renderAt('/research');
    await screen.findByText(/published results are not available here yet/i);
    const context = screen.getByLabelText(/kimore study context/i);
    expect(within(context).getAllByText('Not yet verified').length).toBeGreaterThanOrEqual(2);
    expect(screen.getByText('Status not yet verified')).toBeInTheDocument();
    expect(screen.queryByText(/0 of 3/)).not.toBeInTheDocument();
  });

  it('summarises verified context only for the selected study', async () => {
    mockBenchmarkApi(() => envelope([kimoreRun('ridge', 3), uiprmdRun('logreg', 0.6)]));
    renderAt('/research');
    expect(await screen.findByText('1 of 3 planned')).toBeInTheDocument();
    expect(screen.getByText(`Version ${TEST_VERSION}`)).toBeInTheDocument();
    expect(screen.getByText('Results published')).toBeInTheDocument();
  });
});
