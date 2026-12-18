import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { CameraStage } from '../src/features/perception';

const { adapterCreate, adapterClose } = vi.hoisted(() => ({
  adapterCreate: vi.fn(),
  adapterClose: vi.fn(),
}));

vi.mock('../src/features/perception/MediaPipePoseAdapter', () => ({
  PERCEPTION_PIPELINE_VERSION: 'test-pose-landmarker',
  MediaPipePoseAdapter: {
    create: adapterCreate,
  },
}));

function mockStream() {
  const stop = vi.fn();
  const stream = { getTracks: () => [{ stop }] } as unknown as MediaStream;
  return { stream, stop };
}

describe('CameraStage', () => {
  beforeEach(() => {
    adapterCreate.mockClear();
    adapterClose.mockClear();
    adapterCreate.mockResolvedValue({
      detectForVideo: vi.fn(() => ({ landmarks: [], worldLandmarks: [] })),
      close: adapterClose,
    });
    vi.spyOn(HTMLMediaElement.prototype, 'play').mockResolvedValue();
    vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockImplementation(() => null);
    vi.stubGlobal(
      'requestAnimationFrame',
      vi.fn(() => 1),
    );
    vi.stubGlobal('cancelAnimationFrame', vi.fn());
  });

  it('does not request camera access until the user starts it', () => {
    const getUserMedia = vi.fn();
    vi.stubGlobal('navigator', Object.assign(Object.create(navigator), { mediaDevices: { getUserMedia } }));
    render(<CameraStage />);
    expect(getUserMedia).not.toHaveBeenCalled();
  });

  it('uses one stream, creates local pose frames, and releases an owned stream on stop', async () => {
    const { stream, stop } = mockStream();
    const getUserMedia = vi.fn().mockResolvedValue(stream);
    vi.stubGlobal('navigator', Object.assign(Object.create(navigator), { mediaDevices: { getUserMedia } }));
    const onCameraMetadata = vi.fn();
    render(<CameraStage onCameraMetadata={onCameraMetadata} />);

    fireEvent.click(screen.getByRole('button', { name: 'Start camera' }));
    await screen.findByRole('button', { name: /Stop tracking/ });
    expect(getUserMedia).toHaveBeenCalledTimes(1);
    expect(adapterCreate).toHaveBeenCalledTimes(1);
    expect(onCameraMetadata).toHaveBeenCalledWith(
      expect.objectContaining({
        mirrored: true,
        requested_fps: 30,
        pipeline_version: expect.stringContaining('pose-landmarker'),
      }),
    );

    fireEvent.click(screen.getByRole('button', { name: /Stop tracking/ }));
    await waitFor(() => expect(stop).toHaveBeenCalledTimes(1));
    expect(adapterClose).toHaveBeenCalledTimes(1);
  });

  it('reuses a P1-supplied stream without requesting another camera stream', async () => {
    const { stream, stop } = mockStream();
    const getUserMedia = vi.fn();
    vi.stubGlobal('navigator', Object.assign(Object.create(navigator), { mediaDevices: { getUserMedia } }));
    render(<CameraStage cameraStream={stream} />);

    fireEvent.click(screen.getByRole('button', { name: 'Start camera' }));
    await screen.findByRole('button', { name: /Stop tracking/ });
    expect(getUserMedia).not.toHaveBeenCalled();

    fireEvent.click(screen.getByRole('button', { name: /Stop tracking/ }));
    await waitFor(() => expect(adapterClose).toHaveBeenCalledTimes(1));
    expect(stop).not.toHaveBeenCalled();
  });

  it('explains denied permission and offers a retry', async () => {
    const getUserMedia = vi.fn().mockRejectedValue(new DOMException('Denied', 'NotAllowedError'));
    vi.stubGlobal('navigator', Object.assign(Object.create(navigator), { mediaDevices: { getUserMedia } }));
    render(<CameraStage />);

    fireEvent.click(screen.getByRole('button', { name: 'Start camera' }));
    expect(await screen.findByText(/camera permission was denied/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Try again' })).toBeInTheDocument();
  });

  it('cancels pending camera setup and stops the late stream', async () => {
    const { stream, stop } = mockStream();
    let finish!: (stream: MediaStream) => void;
    const pending = new Promise<MediaStream>((resolve) => {
      finish = resolve;
    });
    const getUserMedia = vi.fn().mockReturnValue(pending);
    vi.stubGlobal('navigator', Object.assign(Object.create(navigator), { mediaDevices: { getUserMedia } }));
    render(<CameraStage />);
    fireEvent.click(screen.getByRole('button', { name: 'Start camera' }));
    fireEvent.click(screen.getByRole('button', { name: /Cancel camera setup/ }));
    await act(async () => {
      finish(stream);
      await pending;
    });
    await waitFor(() => expect(stop).toHaveBeenCalledTimes(1));
    expect(adapterCreate).not.toHaveBeenCalled();
    expect(screen.getByRole('button', { name: 'Start camera' })).toBeInTheDocument();
  });

  it('cancels a pending P1 camera lease without stopping an externally shared stream', async () => {
    const { stream, stop } = mockStream();
    let finish!: (stream: MediaStream) => void;
    const pending = new Promise<MediaStream>((resolve) => {
      finish = resolve;
    });
    let signal!: AbortSignal;
    const requestCameraStream = vi.fn((leaseSignal: AbortSignal) => {
      signal = leaseSignal;
      return pending;
    });
    const onTrackingStateChange = vi.fn();
    render(
      <CameraStage requestCameraStream={requestCameraStream} onTrackingStateChange={onTrackingStateChange} />,
    );
    fireEvent.click(screen.getByRole('button', { name: 'Start camera' }));
    expect(signal.aborted).toBe(false);
    fireEvent.click(screen.getByRole('button', { name: 'Cancel camera setup' }));
    expect(signal.aborted).toBe(true);
    await act(async () => {
      finish(stream);
      await pending;
    });
    await waitFor(() => expect(onTrackingStateChange).toHaveBeenLastCalledWith('idle'));
    expect(adapterCreate).not.toHaveBeenCalled();
    expect(stop).not.toHaveBeenCalled();
    expect(screen.getByRole('button', { name: 'Start camera' })).toBeInTheDocument();
  });

  it('releases the P1 lease on stop and unmount while leaving stream ownership with P1', async () => {
    const { stream, stop } = mockStream();
    let signal!: AbortSignal;
    const requestCameraStream = vi.fn(async (leaseSignal: AbortSignal) => {
      signal = leaseSignal;
      return stream;
    });
    const stage = render(<CameraStage requestCameraStream={requestCameraStream} />);
    fireEvent.click(screen.getByRole('button', { name: 'Start camera' }));
    await screen.findByRole('button', { name: 'Stop tracking' });
    fireEvent.click(screen.getByRole('button', { name: 'Stop tracking' }));
    expect(signal.aborted).toBe(true);
    expect(stop).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole('button', { name: 'Start camera' }));
    await screen.findByRole('button', { name: 'Stop tracking' });
    stage.unmount();
    expect(signal.aborted).toBe(true);
    expect(stop).not.toHaveBeenCalled();
  });
});
