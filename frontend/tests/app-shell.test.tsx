import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { evaluatorUser, supervisorUser } from '../src/features/auth';
import { exercisesPayload, mockFetchJson, renderAt } from './utils';

const routes: Array<[string, RegExp]> = [
  ['/', /understand your movement/i],
  ['/exercises', /^exercises$/i],
  ['/motion-mirror', /^motionmirror$/i],
  ['/sessions', /^my sessions$/i],
  ['/supervisor', /^supervisor workspace$/i],
  ['/research', /^research lab$/i],
  ['/settings', /^settings$/i],
];

describe('application shell', () => {
  it.each(routes)('renders the %s route with its page heading', async (path, heading) => {
    mockFetchJson(exercisesPayload);
    renderAt(path);
    expect(await screen.findByRole('heading', { level: 1, name: heading })).toBeInTheDocument();
  });

  it('shows only the trainee menu to a trainee', async () => {
    mockFetchJson(exercisesPayload);
    renderAt('/');
    const nav = screen.getAllByRole('navigation', { name: 'Main' })[0];
    expect(within(nav).getByRole('link', { name: 'Capture' })).toBeInTheDocument();
    expect(within(nav).getByRole('link', { name: 'My Sessions' })).toBeInTheDocument();
    expect(within(nav).queryByRole('link', { name: /review queue/i })).not.toBeInTheDocument();
    expect(within(nav).queryByRole('link', { name: /benchmark/i })).not.toBeInTheDocument();
    expect(within(nav).queryByRole('link', { name: /settings/i })).not.toBeInTheDocument();
  });

  it('shows the supervisor menu and lands on the review queue', async () => {
    mockFetchJson(exercisesPayload);
    renderAt('/', { user: supervisorUser });
    const nav = screen.getAllByRole('navigation', { name: 'Main' })[0];
    for (const label of ['Review Queue', 'Sessions', 'References']) {
      expect(within(nav).getByRole('link', { name: label })).toBeInTheDocument();
    }
    expect(within(nav).queryByRole('link', { name: 'Capture' })).not.toBeInTheDocument();
    expect(
      await screen.findByRole('heading', { level: 1, name: /^supervisor workspace$/i }),
    ).toBeInTheDocument();
    expect(within(nav).getByRole('link', { name: 'Review Queue' })).toHaveAttribute('aria-current', 'page');
  });

  it('shows the evaluator menu and lands on the benchmark', async () => {
    mockFetchJson(exercisesPayload);
    renderAt('/', { user: evaluatorUser });
    const nav = screen.getAllByRole('navigation', { name: 'Main' })[0];
    expect(within(nav).getByRole('link', { name: 'Benchmark' })).toBeInTheDocument();
    expect(within(nav).queryByRole('link', { name: 'Capture' })).not.toBeInTheDocument();
    expect(await screen.findByRole('heading', { level: 1, name: /^research lab$/i })).toBeInTheDocument();
  });

  it('navigates to Exercises from the primary action', async () => {
    mockFetchJson(exercisesPayload);
    renderAt('/');
    await userEvent.click(await screen.findByRole('link', { name: /start a session/i }));
    expect(await screen.findByRole('heading', { level: 1, name: /^exercises$/i })).toBeInTheDocument();
  });

  it('shows a helpful page for unknown routes', async () => {
    renderAt('/does-not-exist');
    expect(await screen.findByRole('heading', { name: /couldn't find that page/i })).toBeInTheDocument();
  });

  it('does not expose developer infrastructure to users', async () => {
    mockFetchJson(exercisesPayload);
    const { container } = renderAt('/');
    await screen.findByText('Forward Arm Raise');
    const text = container.textContent ?? '';
    for (const forbidden of [
      /health/i,
      /backend/i,
      /database/i,
      /\bAPI\b/,
      /\bCI\b/,
      /\bP[1-4]\b/,
      /phase 0/i,
    ]) {
      expect(text).not.toMatch(forbidden);
    }
  });
});

describe('supervisor workspace boundary', () => {
  it('does not render protected panels for a trainee', async () => {
    renderAt('/supervisor');
    expect(await screen.findByRole('heading', { name: /supervisor sign-in required/i })).toBeInTheDocument();
    expect(screen.queryByRole('tab', { name: /reference approval/i })).not.toBeInTheDocument();
  });

  it('opens the workspace for a supervisor account', async () => {
    mockFetchJson({ data: [], request_id: 'x' });
    renderAt('/supervisor?tab=references', { user: supervisorUser });
    expect(await screen.findByRole('tab', { name: /reference approval/i })).toBeInTheDocument();
  });
});
