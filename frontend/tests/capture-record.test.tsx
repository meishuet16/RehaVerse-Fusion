import { act, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { rebaseRecording } from '../src/features/capture/lib/recordingFrames';
import { PERCEPTION_COORDINATE_VERSION } from '../src/features/perception';
import type { CameraStageProps } from '../src/features/perception';
import type { CameraMetadata, PoseFrame } from '../src/shared/types/contracts';
import { exercisesPayload, referenceRow, renderAt } from './utils';

vi.mock('../src/features/capture/components/ModelViewer', () => ({
  default: () => <span data-testid="model-viewer" />,
}));

// jsdom has no camera or pose model: the stage is replaced by buttons that drive its callbacks.
let stage: CameraStageProps = {};
vi.mock('../src/features/perception', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../src/features/perception')>()),
  CameraStage: (props: CameraStageProps) => {
    stage = props;
    return <div aria-label="Local camera pose tracking" />;
  },
}));

afterEach(() => {
  vi.unstubAllGlobals();
});

const point = (id: number) => ({ id, x: 0.1, y: 0.2, z: 0.3, visibility: 0.9, presence: 0.9 });
const frame = (index: number, t_ms: number, detected = true): PoseFrame => ({
  frame_index: index,
  t_ms,
  detected,
  landmarks: detected ? [11, 12, 13, 14, 15, 16, 23, 24, 0, 1].map(point) : [],
  capture_issue: detected ? null : 'POSE_NOT_DETECTED',
});

describe('rebaseRecording', () => {
  it('starts at time 0 and frame 0 and keeps gaps between frames', () => {
    const rebased = rebaseRecording([frame(300, 10_000), frame(301, 10_034), frame(304, 10_134)]);
    expect(rebased.map((f) => [f.frame_index, f.t_ms])).toEqual([
      [0, 0],
      [1, 34],
      [4, 134],
    ]);
  });
  it('returns nothing for an empty recording', () => {
    expect(rebaseRecording([])).toEqual([]);
  });
});

const sessionView = (status: string) => ({
  binding: {
    session_id: 's-1',
    analysis_id: 'a-1',
    reference_id: 'ref-far',
    reference_revision: 3,
    exercise_id: 'FORWARD_ARM_RAISE',
  },
  status,
  created_at: '2026-12-18T00:00:00Z',
});

const refSequence = {
  schema_version: '1.0',
  source: 'APPROVED_RECORDING',
  coordinate_space: 'WORLD_M',
  pipeline_version: 'pipe-1',
  framing_revision: 'frame-1',
  coordinate_version: PERCEPTION_COORDINATE_VERSION,
  frames: [],
};

type Call = { method: string; path: string; body: unknown };

function fakeServer(analyseStatus: string, options: { analyse422?: boolean } = {}) {
  const calls: Call[] = [];
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url: RequestInfo | URL, init?: RequestInit) => {
      const path = String(url).replace('/api/v1', '');
      const method = init?.method ?? 'GET';
      calls.push({ method, path, body: init?.body ? JSON.parse(String(init.body)) : undefined });
      let data: unknown;
      let status = 200;
      if (path === '/exercises') return Response.json(exercisesPayload);
      if (path.startsWith('/references?')) data = [referenceRow()];
      else if (path === '/references/ref-far/revisions/3')
        data = {
          reference_id: 'ref-far',
          revision: 3,
          exercise_id: 'FORWARD_ARM_RAISE',
          approval_status: 'APPROVED',
          sequence: refSequence,
          provenance: 'SUPERVISOR_RECORDED',
        };
      else if (method === 'POST' && path === '/sessions') {
        data = { session_id: 's-1', status: 'CREATED' };
        status = 201;
      } else if (path.endsWith('/analyse')) {
        if (options.analyse422) {
          return Response.json(
            { error: { code: 'INVALID_DATA', message: 'The capture is too long.' }, request_id: 'r' },
            { status: 422 },
          );
        }
        data = sessionView(analyseStatus);
      } else if (path.endsWith('/save')) data = sessionView('SAVED');
      else if (path.endsWith('/consent/revoke'))
        data = { session_id: 's-1', consent_version: 'v1', granted_at: 'a', revoked_at: 'b', active: false };
      else if (method === 'DELETE') data = { session_id: 's-1', deleted: true };
      else throw new Error(`Unexpected fetch ${method} ${path}`);
      return new Response(JSON.stringify({ data, request_id: 'r' }), {
        status,
        headers: { 'Content-Type': 'application/json' },
      });
    }),
  );
  return calls;
}

async function reachRecordStep() {
  renderAt('/exercises');
  await userEvent.click(await screen.findByRole('button', { name: /forward arm raise/i }));
  await userEvent.click(screen.getByRole('button', { name: /continue/i }));
  await userEvent.click(await screen.findByRole('button', { name: /forward raise, slow/i }));
  await userEvent.click(screen.getByRole('button', { name: /continue/i }));
  await userEvent.click(screen.getByRole('checkbox', { name: /no video is saved/i }));
  await userEvent.click(screen.getByRole('button', { name: /continue/i }));
}

const cameraReport = (overrides: Partial<CameraMetadata> = {}): CameraMetadata => ({
  device_pseudonym: null,
  resolution: { width: 640, height: 480 },
  mirrored: true,
  requested_fps: 30,
  pipeline_version: 'pipe-1',
  framing_protocol_revision: 'frame-1',
  ...overrides,
});

/** The stage reports its metadata, then starts tracking, as the real CameraStage does. */
function cameraLive(metadata: CameraMetadata | null = cameraReport()) {
  act(() => {
    if (metadata) stage.onCameraMetadata?.(metadata);
    stage.onTrackingStateChange?.('tracking');
  });
}

function emit(frames: PoseFrame[]) {
  act(() => frames.forEach((f) => stage.onPoseFrame?.(f)));
}

describe('record, analyse and save', () => {
  it('sends the recorded frames with the versions the camera reported, then saves and offers MotionMirror', async () => {
    const calls = fakeServer('ANALYSED');
    await reachRecordStep();
    const start = screen.getByRole('button', { name: 'Start recording' });
    expect(start).toBeDisabled();
    cameraLive();
    await waitFor(() => expect(start).toBeEnabled());

    await userEvent.click(start);
    emit([frame(500, 20_000), frame(501, 20_033, false), frame(502, 20_066)]);
    await userEvent.click(screen.getByRole('button', { name: 'Stop recording' }));

    expect(await screen.findByText(/analysis ready\. not saved yet/i)).toBeInTheDocument();
    const analyse = calls.find((c) => c.path.endsWith('/analyse'));
    const sent = analyse?.body as {
      reference_revision: number;
      attempt: {
        source: string;
        pipeline_version: string;
        framing_revision: string;
        coordinate_version: string;
        frames: { frame_index: number; t_ms: number; detected: boolean; landmarks: { id: number }[] }[];
      };
    };
    expect(sent.reference_revision).toBe(3);
    expect(sent.attempt.source).toBe('CAMERA');
    expect(sent.attempt.pipeline_version).toBe('pipe-1');
    expect(sent.attempt.framing_revision).toBe('frame-1');
    expect(sent.attempt.coordinate_version).toBe(PERCEPTION_COORDINATE_VERSION);
    expect(sent.attempt.frames.map((f) => [f.frame_index, f.t_ms, f.detected])).toEqual([
      [0, 0, true],
      [1, 33, false],
      [2, 66, true],
    ]);
    // Only the 8 required joints leave the browser, and an undetected frame carries none.
    expect(sent.attempt.frames[0].landmarks.map((l) => l.id)).toEqual([11, 12, 13, 14, 15, 16, 23, 24]);
    expect(sent.attempt.frames[1].landmarks).toEqual([]);
    expect(screen.getByRole('button', { name: /view motionmirror/i })).toBeDisabled();

    await userEvent.click(screen.getByRole('button', { name: /save attempt/i }));
    expect(await screen.findByText(/your attempt is in your history/i)).toBeInTheDocument();
    expect(calls.some((c) => c.path === '/sessions/s-1/save')).toBe(true);
    expect(screen.getByRole('link', { name: /view motionmirror/i })).toBeInTheDocument();
  });

  it('says a rejected attempt could not be assessed and offers no save', async () => {
    fakeServer('UNASSESSABLE');
    await reachRecordStep();
    cameraLive();
    const start = screen.getByRole('button', { name: 'Start recording' });
    await waitFor(() => expect(start).toBeEnabled());
    await userEvent.click(start);
    emit([frame(0, 0, false), frame(1, 33, false)]);
    await userEvent.click(screen.getByRole('button', { name: 'Stop recording' }));

    expect(await screen.findByText(/could not be assessed/i)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /save attempt/i })).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: /record again/i })).toBeInTheDocument();
  });

  it('drops the recording when the camera stops mid-recording', async () => {
    const calls = fakeServer('ANALYSED');
    await reachRecordStep();
    cameraLive();
    const start = screen.getByRole('button', { name: 'Start recording' });
    await waitFor(() => expect(start).toBeEnabled());
    await userEvent.click(start);
    emit([frame(0, 0)]);
    act(() => stage.onTrackingStateChange?.('idle'));
    expect(await screen.findByRole('button', { name: 'Start recording' })).toBeDisabled();
    expect(calls.some((c) => c.path.endsWith('/analyse'))).toBe(false);
  });

  it('configures the camera stage with the reference framing profile', async () => {
    fakeServer('ANALYSED');
    await reachRecordStep();
    expect(stage.framingProtocolRevision).toBe('frame-1');
  });
});

describe('capture profile', () => {
  const sessionCalls = (calls: Call[]) =>
    calls.filter((c) => c.path === '/sessions' || c.path.endsWith('/analyse'));

  it.each([
    ['a different pose model', { pipeline_version: 'other-model' }, /different pose model/i],
    ['a different framing profile', { framing_protocol_revision: 'frame-2' }, /different framing profile/i],
    ['no pose model reported', { pipeline_version: null }, /did not report which pose model/i],
    ['no framing profile', { framing_protocol_revision: null }, /not using an approved framing profile/i],
  ])('refuses to record with %s and sends nothing', async (_name, override, reason) => {
    const calls = fakeServer('ANALYSED');
    await reachRecordStep();
    cameraLive(cameraReport(override));
    expect(await screen.findByText(reason)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Start recording' })).toBeDisabled();
    expect(sessionCalls(calls)).toEqual([]);
  });

  it('refuses to record before the camera has reported its metadata', async () => {
    const calls = fakeServer('ANALYSED');
    await reachRecordStep();
    cameraLive(null);
    expect(await screen.findByText(/has not reported how it is set up/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Start recording' })).toBeDisabled();
    expect(sessionCalls(calls)).toEqual([]);
  });

  it('forgets the metadata when the camera stops, so it cannot be recorded without a new report', async () => {
    fakeServer('ANALYSED');
    await reachRecordStep();
    cameraLive();
    await waitFor(() => expect(screen.getByRole('button', { name: 'Start recording' })).toBeEnabled());
    act(() => stage.onTrackingStateChange?.('idle'));
    act(() => stage.onTrackingStateChange?.('tracking'));
    await waitFor(() => expect(screen.getByRole('button', { name: 'Start recording' })).toBeDisabled());
  });
});

describe('abandoned and failed recordings', () => {
  async function startRecording() {
    await reachRecordStep();
    cameraLive();
    const start = screen.getByRole('button', { name: 'Start recording' });
    await waitFor(() => expect(start).toBeEnabled());
    await userEvent.click(start);
  }
  const requests = (calls: Call[]) =>
    calls.filter((c) => c.path === '/sessions' || c.path.endsWith('/analyse'));

  it('stops everything when the trainee steps back to Camera while recording', async () => {
    const calls = fakeServer('ANALYSED');
    await startRecording();
    emit([frame(0, 0), frame(1, 33)]);
    await userEvent.click(screen.getByRole('button', { name: /back/i }));
    // Late frames, including one that would hit the time limit, must not start a submission.
    emit([frame(2, 66), frame(3, 20_000)]);
    expect(requests(calls)).toEqual([]);
  });

  it('stops everything when the trainee jumps away with the step rail', async () => {
    const calls = fakeServer('ANALYSED');
    await startRecording();
    emit([frame(0, 0)]);
    await userEvent.click(screen.getByRole('button', { name: /exercise/i }));
    emit([frame(1, 20_001)]);
    expect(requests(calls)).toEqual([]);
  });

  it('does not submit when the privacy notice is revoked on the Camera step', async () => {
    const calls = fakeServer('ANALYSED');
    await startRecording();
    emit([frame(0, 0)]);
    await userEvent.click(screen.getByRole('button', { name: /back/i }));
    await userEvent.click(screen.getByRole('checkbox', { name: /no video is saved/i }));
    emit([frame(1, 20_000)]);
    expect(requests(calls)).toEqual([]);
    expect(screen.getByRole('button', { name: /continue/i })).toBeDisabled();
  });

  it('returns to a stopped camera after the stage was unmounted by leaving the camera steps', async () => {
    fakeServer('ANALYSED');
    await startRecording();
    // Camera and Record share one mounted stage; stepping back to Reference unmounts it.
    await userEvent.click(screen.getByRole('button', { name: /back/i }));
    await userEvent.click(screen.getByRole('button', { name: /back/i }));
    await userEvent.click(screen.getByRole('button', { name: /continue/i }));
    await userEvent.click(screen.getByRole('button', { name: /continue/i }));
    expect(screen.getByRole('button', { name: 'Start recording' })).toBeDisabled();
  });

  it('deletes an unsaved analysed attempt when the trainee leaves the Record step', async () => {
    const calls = fakeServer('ANALYSED');
    await startRecording();
    emit([frame(0, 0), frame(1, 33)]);
    await userEvent.click(screen.getByRole('button', { name: 'Stop recording' }));
    expect(await screen.findByText(/analysis ready/i)).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: /back/i }));
    await waitFor(() =>
      expect(calls.some((c) => c.method === 'DELETE' && c.path === '/sessions/s-1')).toBe(true),
    );
  });

  it('deletes the rejected attempt before recording again', async () => {
    const calls = fakeServer('UNASSESSABLE');
    await startRecording();
    emit([frame(0, 0, false), frame(1, 33, false)]);
    await userEvent.click(screen.getByRole('button', { name: 'Stop recording' }));
    await userEvent.click(await screen.findByRole('button', { name: /record again/i }));
    await waitFor(() => expect(calls.some((c) => c.method === 'DELETE')).toBe(true));
    await waitFor(() => expect(screen.getByRole('button', { name: 'Start recording' })).toBeEnabled());
  });

  it('keeps a saved attempt when the trainee records another', async () => {
    const calls = fakeServer('ANALYSED');
    await startRecording();
    emit([frame(0, 0), frame(1, 33)]);
    await userEvent.click(screen.getByRole('button', { name: 'Stop recording' }));
    await userEvent.click(await screen.findByRole('button', { name: /save attempt/i }));
    await userEvent.click(await screen.findByRole('button', { name: /record another/i }));
    expect(calls.some((c) => c.method === 'DELETE')).toBe(false);
  });

  it('lets the trainee discard a rejected recording and record again without resending it', async () => {
    const calls = fakeServer('ANALYSED', { analyse422: true });
    await startRecording();
    emit([frame(0, 0), frame(1, 33)]);
    await userEvent.click(screen.getByRole('button', { name: 'Stop recording' }));

    expect(await screen.findByText(/we couldn't analyse the attempt/i)).toBeInTheDocument();
    // The same frames cannot succeed, so no plain retry is offered.
    expect(screen.queryByRole('button', { name: /^try again$/i })).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: /start recording/i })).toBeDisabled();

    await userEvent.click(screen.getByRole('button', { name: /discard and record again/i }));
    // The session that was created before analyse failed is removed.
    await waitFor(() =>
      expect(calls.some((c) => c.method === 'DELETE' && c.path === '/sessions/s-1')).toBe(true),
    );
    const fresh = screen.getByRole('button', { name: 'Start recording' });
    await waitFor(() => expect(fresh).toBeEnabled());

    const analyseBefore = calls.filter((c) => c.path.endsWith('/analyse')).length;
    await userEvent.click(fresh);
    emit([frame(10, 5_000)]);
    await userEvent.click(screen.getByRole('button', { name: 'Stop recording' }));
    await waitFor(() =>
      expect(calls.filter((c) => c.path.endsWith('/analyse'))).toHaveLength(analyseBefore + 1),
    );
    const second = calls.filter((c) => c.path.endsWith('/analyse')).at(-1)?.body as {
      attempt: { frames: unknown[] };
    };
    expect(second.attempt.frames).toHaveLength(1);
  });

  it('tells the trainee that saving opens review and lets them withdraw it', async () => {
    const calls = fakeServer('ANALYSED');
    await startRecording();
    emit([frame(0, 0), frame(1, 33)]);
    await userEvent.click(screen.getByRole('button', { name: 'Stop recording' }));
    expect(await screen.findByText(/supervisor replay and review this attempt/i)).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: /save attempt/i }));
    expect(await screen.findByText(/your supervisor can replay and review it/i)).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: /withdraw replay and review access/i }));
    expect(await screen.findByText(/replay and supervisor review are closed/i)).toBeInTheDocument();
    expect(calls.some((c) => c.method === 'POST' && c.path === '/sessions/s-1/consent/revoke')).toBe(true);
    expect(screen.queryByRole('button', { name: /withdraw replay/i })).not.toBeInTheDocument();
  });
});
