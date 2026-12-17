import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { demoUser } from '../src/features/auth';
import { exercisesPayload, mockFetchJson, renderAt } from './utils';

// jsdom has no WebGL, so the 3D canvas is replaced by a stub.
vi.mock('../src/features/capture/components/ModelViewer', () => ({
  default: ({ src }: { src: string }) => <span data-testid="model-viewer" data-src={src} />,
}));

describe('capture page', () => {
  it('shows a 3D model on each exercise card', async () => {
    mockFetchJson(exercisesPayload);
    renderAt('/exercises');
    await waitFor(() =>
      expect(screen.getAllByTestId('model-viewer').map((viewer) => viewer.dataset.src)).toEqual([
        '/exercises/forward-arm-raise.glb',
        '/exercises/shoulder-abduction.glb',
      ]),
    );
  });

  it('lets the demo trainee pick an approved reference and unlocks recording after the privacy notice', async () => {
    mockFetchJson(exercisesPayload);
    renderAt('/exercises');
    expect(await screen.findByRole('heading', { level: 1, name: /^capture$/i })).toBeInTheDocument();

    const continueButton = screen.getByRole('button', { name: /continue/i });
    expect(continueButton).toBeDisabled();
    await userEvent.click(await screen.findByRole('button', { name: /forward arm raise/i }));
    await userEvent.click(continueButton);

    // Only references approved for the chosen exercise are offered.
    expect(screen.getByRole('button', { name: /forward raise, slow/i })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /side raise/i })).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: /continue/i })).toBeDisabled();
    await userEvent.click(screen.getByRole('button', { name: /forward raise, slow/i }));
    await userEvent.click(screen.getByRole('button', { name: /continue/i }));

    await userEvent.click(screen.getByRole('checkbox', { name: /no video is saved/i }));
    await userEvent.click(screen.getByRole('button', { name: /continue/i }));
    expect(screen.getByRole('button', { name: /start recording/i })).toBeEnabled();
  });

  it('keeps recording locked when no reference is approved for the account', async () => {
    mockFetchJson(exercisesPayload);
    renderAt('/exercises', { user: { ...demoUser, approvedReferences: [] } });
    await userEvent.click(await screen.findByRole('button', { name: /forward arm raise/i }));
    await userEvent.click(screen.getByRole('button', { name: /continue/i }));
    expect(screen.getByText('No approved reference yet')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: /^record/i }));
    expect(screen.getByRole('button', { name: /start recording/i })).toBeDisabled();
    expect(screen.getByText(/an approved reference/i)).toBeInTheDocument();
  });

  it('clears the chosen reference when the exercise changes', async () => {
    mockFetchJson(exercisesPayload);
    renderAt('/exercises');
    await userEvent.click(await screen.findByRole('button', { name: /forward arm raise/i }));
    await userEvent.click(screen.getByRole('button', { name: /continue/i }));
    await userEvent.click(screen.getByRole('button', { name: /forward raise, slow/i }));
    await userEvent.click(screen.getByRole('button', { name: /^exercise/i }));
    await userEvent.click(await screen.findByRole('button', { name: /shoulder abduction/i }));
    await userEvent.click(screen.getByRole('button', { name: /continue/i }));
    expect(screen.getByRole('button', { name: /side raise/i })).toHaveAttribute('aria-pressed', 'false');
    expect(screen.getByRole('button', { name: /continue/i })).toBeDisabled();
  });

  it('explains each step in an info tip instead of on-page text', async () => {
    mockFetchJson(exercisesPayload);
    renderAt('/exercises');
    await userEvent.click(await screen.findByRole('button', { name: 'About exercises' }));
    expect(screen.getByRole('tooltip')).toHaveTextContent(/only these two exercises/i);
  });
});

describe('record control', () => {
  it('starts and stops the timer once everything is ready', async () => {
    mockFetchJson(exercisesPayload);
    renderAt('/exercises');
    await userEvent.click(await screen.findByRole('button', { name: /forward arm raise/i }));
    await userEvent.click(screen.getByRole('button', { name: /continue/i }));
    await userEvent.click(screen.getByRole('button', { name: /forward raise, slow/i }));
    await userEvent.click(screen.getByRole('button', { name: /continue/i }));
    await userEvent.click(screen.getByRole('checkbox', { name: /no video is saved/i }));
    await userEvent.click(screen.getByRole('button', { name: /continue/i }));

    // The Record step is a UI preview: it must say so and must not claim to capture anything.
    expect(screen.getByRole('note')).toHaveTextContent(/ui preview only/i);
    expect(screen.getByRole('button', { name: 'View MotionMirror' })).toBeDisabled();
    expect(
      screen.getByText(/MotionMirror becomes available after an analysis is saved/i),
    ).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Start recording preview' }));
    expect(screen.getByText(/nothing is captured yet/i)).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Stop recording preview' }));
    expect(screen.getByText(/no movement was captured/i)).toBeInTheDocument();
  });

  it('keeps the same camera stage mounted from the camera step to the record step', async () => {
    mockFetchJson(exercisesPayload);
    renderAt('/exercises');
    await userEvent.click(await screen.findByRole('button', { name: /forward arm raise/i }));
    await userEvent.click(screen.getByRole('button', { name: /continue/i }));
    await userEvent.click(screen.getByRole('button', { name: /forward raise, slow/i }));
    await userEvent.click(screen.getByRole('button', { name: /continue/i }));
    const stage = screen.getByLabelText('Local camera pose tracking');
    await userEvent.click(screen.getByRole('checkbox', { name: /no video is saved/i }));
    await userEvent.click(screen.getByRole('button', { name: /continue/i }));
    expect(screen.getByLabelText('Local camera pose tracking')).toBe(stage);
    expect(stage).toBeInTheDocument();
  });
});
