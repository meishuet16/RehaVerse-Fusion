import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { exercisesPayload, mockFetchRoutes, referenceEnvelope, referenceRow, renderAt } from './utils';

// jsdom has no WebGL, so the 3D canvas is replaced by a stub.
vi.mock('../src/features/capture/components/ModelViewer', () => ({
  default: ({ src }: { src: string }) => <span data-testid="model-viewer" data-src={src} />,
}));

const FAR = '/references?exercise_id=FORWARD_ARM_RAISE';
const SAB = '/references?exercise_id=SHOULDER_ABDUCTION';
const farRows = [
  referenceRow(),
  referenceRow({
    reference_id: 'ref-far-b',
    revision: 1,
    name: 'Forward raise, standard',
    source: 'Synthetic sample',
  }),
];
const sabRows = [
  referenceRow({
    reference_id: 'ref-sab',
    revision: 2,
    exercise_id: 'SHOULDER_ABDUCTION',
    name: 'Side raise, standard',
  }),
];

afterEach(() => {
  vi.unstubAllGlobals();
});

async function openReferenceStep(exercise = /forward arm raise/i) {
  await userEvent.click(await screen.findByRole('button', { name: exercise }));
  await userEvent.click(screen.getByRole('button', { name: /continue/i }));
}

async function reachRecordStep() {
  await openReferenceStep();
  await userEvent.click(await screen.findByRole('button', { name: /forward raise, slow/i }));
  await userEvent.click(screen.getByRole('button', { name: /continue/i }));
  await userEvent.click(screen.getByRole('checkbox', { name: /no video is saved/i }));
  await userEvent.click(screen.getByRole('button', { name: /continue/i }));
}

describe('capture page', () => {
  it('shows a 3D model on each exercise card', async () => {
    mockFetchRoutes({ '/exercises': { body: exercisesPayload } });
    renderAt('/exercises');
    await waitFor(() =>
      expect(screen.getAllByTestId('model-viewer').map((viewer) => viewer.dataset.src)).toEqual([
        '/exercises/forward-arm-raise.glb',
        '/exercises/shoulder-abduction.glb',
      ]),
    );
  });

  it('offers the approved references the API returns for a signed-in trainee and unlocks recording', async () => {
    // The user object carries no references: they come only from GET /references.
    const fetchMock = mockFetchRoutes({
      '/exercises': { body: exercisesPayload },
      [FAR]: referenceEnvelope(farRows),
    });
    renderAt('/exercises');
    expect(await screen.findByRole('heading', { level: 1, name: /^capture$/i })).toBeInTheDocument();

    const continueButton = screen.getByRole('button', { name: /continue/i });
    expect(continueButton).toBeDisabled();
    await openReferenceStep();

    expect(await screen.findByRole('button', { name: /forward raise, slow/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /forward raise, standard/i })).toBeInTheDocument();
    expect(fetchMock.mock.calls.some(([url]) => String(url).endsWith(FAR))).toBe(true);
    expect(screen.getByRole('button', { name: /continue/i })).toBeDisabled();
    await userEvent.click(screen.getByRole('button', { name: /forward raise, slow/i }));
    await userEvent.click(screen.getByRole('button', { name: /continue/i }));

    await userEvent.click(screen.getByRole('checkbox', { name: /no video is saved/i }));
    await userEvent.click(screen.getByRole('button', { name: /continue/i }));
    expect(screen.getByRole('button', { name: /start recording/i })).toBeEnabled();
  });

  it('selects by reference id and revision, so two revisions of one reference stay distinct', async () => {
    mockFetchRoutes({
      '/exercises': { body: exercisesPayload },
      [FAR]: referenceEnvelope([
        referenceRow({ revision: 3 }),
        referenceRow({ revision: 2, source: 'Older revision' }),
      ]),
    });
    renderAt('/exercises');
    await openReferenceStep();
    const [newer, older] = await screen.findAllByRole('button', { name: /forward raise, slow/i });
    await userEvent.click(older);
    expect(older).toHaveAttribute('aria-pressed', 'true');
    expect(newer).toHaveAttribute('aria-pressed', 'false');
    expect(older).toHaveTextContent('v2');
  });

  it('shows only the references for the chosen exercise and clears the choice when the exercise changes', async () => {
    mockFetchRoutes({
      '/exercises': { body: exercisesPayload },
      [FAR]: referenceEnvelope(farRows),
      [SAB]: referenceEnvelope(sabRows),
    });
    renderAt('/exercises');
    await openReferenceStep();
    await userEvent.click(await screen.findByRole('button', { name: /forward raise, slow/i }));
    await userEvent.click(screen.getByRole('button', { name: /^exercise/i }));
    await userEvent.click(await screen.findByRole('button', { name: /shoulder abduction/i }));
    await userEvent.click(screen.getByRole('button', { name: /continue/i }));
    expect(await screen.findByRole('button', { name: /side raise/i })).toHaveAttribute(
      'aria-pressed',
      'false',
    );
    expect(screen.queryByRole('button', { name: /forward raise/i })).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: /continue/i })).toBeDisabled();
  });

  it('ignores a revision that is not approved even if the API lists it', async () => {
    mockFetchRoutes({
      '/exercises': { body: exercisesPayload },
      [FAR]: referenceEnvelope([referenceRow({ approval_status: 'WITHDRAWN' })]),
    });
    renderAt('/exercises');
    await openReferenceStep();
    expect(await screen.findByText('No approved reference yet')).toBeInTheDocument();
  });

  it('shows a loading state, then keeps recording locked when no reference is approved', async () => {
    mockFetchRoutes({ '/exercises': { body: exercisesPayload }, [FAR]: referenceEnvelope([]) });
    renderAt('/exercises');
    await openReferenceStep();
    expect(await screen.findByText('No approved reference yet')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: /^record/i }));
    expect(screen.getByRole('button', { name: /start recording/i })).toBeDisabled();
    expect(screen.getByText(/an approved reference/i)).toBeInTheDocument();
  });

  it('shows the load error with a retry, and does not call an HTTP error an outage', async () => {
    let calls = 0;
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        const json = (body: unknown, status = 200) =>
          new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });
        if (url.endsWith('/exercises')) return json(exercisesPayload);
        if (url.endsWith(FAR)) {
          calls += 1;
          return calls === 1
            ? json(
                { error: { code: 'INTERNAL', message: 'Reference service failed.' }, request_id: 'r1' },
                500,
              )
            : json(referenceEnvelope(farRows).body);
        }
        throw new Error(`Unexpected fetch ${url}`);
      }),
    );
    renderAt('/exercises');
    await openReferenceStep();
    expect(await screen.findByText("We couldn't load the approved references")).toBeInTheDocument();
    expect(screen.getByText('Reference service failed.')).toBeInTheDocument();
    expect(screen.queryByText(/not reachable/i)).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: /continue/i })).toBeDisabled();

    await userEvent.click(screen.getByRole('button', { name: /try again/i }));
    expect(await screen.findByRole('button', { name: /forward raise, slow/i })).toBeInTheDocument();
  });

  it('drops a stale selection when the reference is no longer approved on the next visit', async () => {
    let calls = 0;
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        const json = (body: unknown) =>
          new Response(JSON.stringify(body), {
            status: 200,
            headers: { 'Content-Type': 'application/json' },
          });
        if (url.endsWith('/exercises')) return json(exercisesPayload);
        if (url.endsWith(FAR)) {
          calls += 1;
          return json(referenceEnvelope(calls === 1 ? farRows : [farRows[1]]).body);
        }
        throw new Error(`Unexpected fetch ${url}`);
      }),
    );
    renderAt('/exercises');
    await openReferenceStep();
    await userEvent.click(await screen.findByRole('button', { name: /forward raise, slow/i }));
    expect(screen.getByRole('button', { name: /continue/i })).toBeEnabled();

    await userEvent.click(screen.getByRole('button', { name: /^exercise/i }));
    await userEvent.click(screen.getByRole('button', { name: /continue/i }));
    expect(await screen.findByRole('button', { name: /forward raise, standard/i })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /forward raise, slow/i })).not.toBeInTheDocument();
    await waitFor(() => expect(screen.getByRole('button', { name: /continue/i })).toBeDisabled());
  });

  it('keeps Continue and Record locked while a revisit is still validating the selected revision', async () => {
    let calls = 0;
    let release: (response: Response) => void = () => undefined;
    const json = (body: unknown) =>
      new Response(JSON.stringify(body), { status: 200, headers: { 'Content-Type': 'application/json' } });
    vi.stubGlobal(
      'fetch',
      vi.fn((input: RequestInfo | URL) => {
        const url = String(input);
        if (url.endsWith('/exercises')) return Promise.resolve(json(exercisesPayload));
        if (url.endsWith(FAR)) {
          calls += 1;
          if (calls === 1) return Promise.resolve(json(referenceEnvelope(farRows).body));
          return new Promise<Response>((resolve) => {
            release = resolve;
          });
        }
        return Promise.reject(new Error(`Unexpected fetch ${url}`));
      }),
    );
    renderAt('/exercises');
    await openReferenceStep();
    await userEvent.click(await screen.findByRole('button', { name: /forward raise, slow/i }));
    expect(screen.getByRole('button', { name: /continue/i })).toBeEnabled();
    await userEvent.click(screen.getByRole('button', { name: /continue/i }));
    await userEvent.click(screen.getByRole('checkbox', { name: /no video is saved/i }));

    // Back to Reference: the fresh GET is pending, so the earlier choice is not yet confirmed.
    await userEvent.click(screen.getByRole('button', { name: /^reference/i }));
    expect(screen.getByLabelText('Loading references')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /continue/i })).toBeDisabled();
    await userEvent.click(screen.getByRole('button', { name: /^record/i }));
    expect(screen.getByRole('button', { name: /start recording/i })).toBeDisabled();

    // Once the fresh list confirms the same id + revision, the step is usable again.
    await userEvent.click(screen.getByRole('button', { name: /^reference/i }));
    release(json(referenceEnvelope(farRows).body));
    await waitFor(() => expect(screen.getByRole('button', { name: /continue/i })).toBeEnabled());
  });

  it('keeps recording locked when revalidating the selected reference fails', async () => {
    let calls = 0;
    const json = (body: unknown, status = 200) =>
      new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.endsWith('/exercises')) return json(exercisesPayload);
        if (url.endsWith(FAR)) {
          calls += 1;
          return calls === 1
            ? json(referenceEnvelope(farRows).body)
            : json(
                { error: { code: 'INTERNAL', message: 'Reference service failed.' }, request_id: 'r2' },
                500,
              );
        }
        throw new Error(`Unexpected fetch ${url}`);
      }),
    );
    renderAt('/exercises');
    await openReferenceStep();
    await userEvent.click(await screen.findByRole('button', { name: /forward raise, slow/i }));
    await userEvent.click(screen.getByRole('button', { name: /^exercise/i }));
    await userEvent.click(screen.getByRole('button', { name: /continue/i }));
    expect(await screen.findByText("We couldn't load the approved references")).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /continue/i })).toBeDisabled();
    await userEvent.click(screen.getByRole('button', { name: /^record/i }));
    expect(screen.getByRole('button', { name: /start recording/i })).toBeDisabled();
  });

  it('explains each step in an info tip instead of on-page text', async () => {
    mockFetchRoutes({ '/exercises': { body: exercisesPayload } });
    renderAt('/exercises');
    await userEvent.click(await screen.findByRole('button', { name: 'About exercises' }));
    expect(screen.getByRole('tooltip')).toHaveTextContent(/only these two exercises/i);
  });
});

describe('record control', () => {
  it('starts and stops the timer once everything is ready, and keeps the MotionMirror entry point', async () => {
    mockFetchRoutes({ '/exercises': { body: exercisesPayload }, [FAR]: referenceEnvelope(farRows) });
    renderAt('/exercises');
    await reachRecordStep();

    // The Record step is a UI preview: it must say so and must not claim to capture anything.
    expect(screen.getByRole('note')).toHaveTextContent(/ui preview only/i);
    expect(screen.getByRole('button', { name: /view motionmirror/i })).toBeDisabled();
    await userEvent.click(screen.getByRole('button', { name: 'Start recording preview' }));
    expect(screen.getByText(/nothing is captured yet/i)).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Stop recording preview' }));
    expect(screen.getByText(/no movement was captured/i)).toBeInTheDocument();
  });

  it('keeps the same camera stage mounted from the camera step to the record step', async () => {
    mockFetchRoutes({ '/exercises': { body: exercisesPayload }, [FAR]: referenceEnvelope(farRows) });
    renderAt('/exercises');
    await openReferenceStep();
    await userEvent.click(await screen.findByRole('button', { name: /forward raise, slow/i }));
    await userEvent.click(screen.getByRole('button', { name: /continue/i }));
    const stage = screen.getByLabelText('Local camera pose tracking');
    await userEvent.click(screen.getByRole('checkbox', { name: /no video is saved/i }));
    await userEvent.click(screen.getByRole('button', { name: /continue/i }));
    expect(screen.getByLabelText('Local camera pose tracking')).toBe(stage);
    expect(stage).toBeInTheDocument();
  });
});
