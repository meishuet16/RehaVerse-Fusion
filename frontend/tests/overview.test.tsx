import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { exercisesPayload, mockFetchJson, renderAt } from './utils';

describe('Overview page', () => {
  it('lists the two supported exercises from the API', async () => {
    const fetchMock = mockFetchJson(exercisesPayload);
    renderAt('/');
    expect(await screen.findByRole('heading', { name: 'Forward Arm Raise' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Shoulder Abduction' })).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledWith('/api/v1/exercises', expect.anything());
  });

  it('shows honest empty states instead of invented statistics', async () => {
    mockFetchJson(exercisesPayload);
    const { container } = renderAt('/');
    await screen.findByText('Forward Arm Raise');
    expect(screen.getByText(/no exercise sessions recorded yet/i)).toBeInTheDocument();
    // The activity summary must not show any numeric counts.
    const summary = container.querySelector('.rv-summary');
    expect(summary?.textContent).not.toMatch(/\d/);
  });

  it('explains limitations without clinical claims', async () => {
    mockFetchJson(exercisesPayload);
    renderAt('/');
    expect(await screen.findByText(/replace the judgement of a qualified professional/i)).toBeInTheDocument();
  });

  it('shows a recoverable error when the service is unreachable', async () => {
    const fetchMock = vi.fn().mockRejectedValueOnce(new TypeError('Failed to fetch'));
    fetchMock.mockResolvedValue(
      new Response(JSON.stringify(exercisesPayload), { headers: { 'Content-Type': 'application/json' } }),
    );
    vi.stubGlobal('fetch', fetchMock);
    renderAt('/');

    expect(await screen.findByRole('alert')).toHaveTextContent(/couldn't load the exercise list/i);
    await userEvent.click(screen.getByRole('button', { name: /try again/i }));
    expect(await screen.findByText('Shoulder Abduction')).toBeInTheDocument();
  });
});
