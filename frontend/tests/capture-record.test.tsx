import { act, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { rebaseRecording } from '../src/features/capture/lib/recordingFrames';
import type { CameraStageProps } from '../src/features/perception';
import type { PoseFrame } from '../src/shared/types/contracts';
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
  coordinate_version: 'coord-1',
  frames: [],
};

type Call = { method: string; path: string; body: unknown };

function fakeServer(analyseStatus: string) {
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
      } else if (path.endsWith('/analyse')) data = sessionView(analyseStatus);
      else if (path.endsWith('/save')) data = sessionView('SAVED');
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

function cameraLive() {
  act(() => stage.onTrackingStateChange?.('tracking'));
}

function emit(frames: PoseFrame[]) {
  act(() => frames.forEach((f) => stage.onPoseFrame?.(f)));
}

describe('record, analyse and save', () => {
  it('sends the recorded frames with the reference versions, then saves and offers MotionMirror', async () => {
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
        frames: { frame_index: number; t_ms: number; detected: boolean; landmarks: { id: number }[] }[];
      };
    };
    expect(sent.reference_revision).toBe(3);
    expect(sent.attempt.source).toBe('CAMERA');
    expect(sent.attempt.pipeline_version).toBe('pipe-1');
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
    expect(await screen.findByText('Your attempt is in your history.')).toBeInTheDocument();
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
});
