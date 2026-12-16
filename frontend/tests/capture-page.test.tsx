import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { exercisesPayload, mockFetchJson, renderAt } from './utils';

describe('capture page', () => {
  it('walks through the steps and keeps recording locked without an approved reference', async () => {
    mockFetchJson(exercisesPayload);
    renderAt('/exercises');
    expect(await screen.findByRole('heading', { level: 1, name: /^capture$/i })).toBeInTheDocument();

    const continueButton = screen.getByRole('button', { name: /continue/i });
    expect(continueButton).toBeDisabled();
    await userEvent.click(await screen.findByRole('button', { name: /forward arm raise/i }));
    expect(continueButton).toBeEnabled();
    await userEvent.click(continueButton);

    expect(screen.getByText('No approved reference yet')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /continue/i })).toBeDisabled();

    await userEvent.click(screen.getByRole('button', { name: /record/i }));
    expect(screen.getByRole('button', { name: /start recording/i })).toBeDisabled();
    expect(screen.getByText(/an approved reference/i)).toBeInTheDocument();
  });

  it('explains each step in an info tip instead of on-page text', async () => {
    mockFetchJson(exercisesPayload);
    renderAt('/exercises');
    await userEvent.click(await screen.findByRole('button', { name: 'About exercises' }));
    expect(screen.getByRole('tooltip')).toHaveTextContent(/only these two exercises/i);
  });
});
