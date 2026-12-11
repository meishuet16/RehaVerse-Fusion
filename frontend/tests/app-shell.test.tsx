import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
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

  it('shows user-oriented navigation in the main sidebar', async () => {
    mockFetchJson(exercisesPayload);
    renderAt('/');
    const nav = screen.getAllByRole('navigation', { name: 'Main' })[0];
    for (const label of [
      'Overview',
      'Exercises',
      'MotionMirror',
      'My Sessions',
      'Research Lab',
      'Settings',
    ]) {
      expect(within(nav).getByRole('link', { name: new RegExp(label) })).toBeInTheDocument();
    }
    expect(within(nav).getByRole('link', { name: /supervisor workspace.*authorised/i })).toBeInTheDocument();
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
  it('does not render protected panels without an authorised identity', async () => {
    renderAt('/supervisor');
    expect(await screen.findByRole('heading', { name: /supervisor sign-in required/i })).toBeInTheDocument();
    expect(screen.queryByRole('tab', { name: /reference approval/i })).not.toBeInTheDocument();
  });
});
