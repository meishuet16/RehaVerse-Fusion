import { CameraOff, Camera, Maximize, Minimize, Square } from 'lucide-react';
import { useCallback, useEffect, useRef, useState } from 'react';
import type { PoseFrame } from '../../shared/types/contracts';
import { MediaPipePoseAdapter, PERCEPTION_PIPELINE_VERSION } from './MediaPipePoseAdapter';
import { previewArmAngles } from './previewAngles';
import type { CameraStageProps, CaptureFault } from './types';
import './CameraStage.css';

const REQUIRED_LANDMARKS = [11, 12, 13, 14, 15, 16, 23, 24];
const CONNECTIONS: Array<[number, number]> = [
  [11, 12],
  [11, 13],
  [13, 15],
  [12, 14],
  [14, 16],
  [11, 23],
  [12, 24],
  [23, 24],
];
const SAMPLE_INTERVAL_MS = 1_000 / 30;
type PreviewState =
  | 'No pose detected. Move into the camera view.'
  | 'Keep your shoulders, elbows, wrists, and hips visible.'
  | 'Tracking body landmarks.';

function captureFault(error: unknown): CaptureFault {
  if (error instanceof DOMException) {
    if (error.name === 'NotAllowedError' || error.name === 'PermissionDeniedError') return 'CAMERA_DENIED';
    if (
      error.name === 'NotFoundError' ||
      error.name === 'NotReadableError' ||
      error.name === 'SecurityError'
    ) {
      return 'CAMERA_UNAVAILABLE';
    }
  }
  return 'CAMERA_UNAVAILABLE';
}

function faultText(fault: CaptureFault): string {
  if (fault === 'CAMERA_DENIED')
    return 'Camera permission was denied. Allow camera access in your browser, then try again.';
  if (fault === 'MODEL_UNAVAILABLE')
    return 'The local pose model could not be loaded. Check the app setup, then try again.';
  return 'A camera is unavailable. Check that it is connected and not in use by another app, then try again.';
}

function makePoseFrame(
  frameIndex: number,
  tMs: number,
  normalized: Array<{ x: number; y: number; z: number; visibility?: number; presence?: number }> | undefined,
  world: Array<{ x: number; y: number; z: number }> | undefined,
): PoseFrame {
  if (!normalized?.length || !world?.length) {
    return {
      frame_index: frameIndex,
      t_ms: tMs,
      landmarks: [],
      detected: false,
      capture_issue: 'POSE_NOT_DETECTED',
    };
  }
  const landmarks = world.map((point, id) => ({
    id,
    x: point.x,
    y: point.y,
    z: point.z,
    visibility: normalized[id]?.visibility ?? null,
    presence: normalized[id]?.presence ?? null,
  }));
  const requiredVisible = REQUIRED_LANDMARKS.every((id) => {
    const point = normalized[id];
    return point && (point.visibility ?? 0) >= 0.5 && (point.presence ?? 1) >= 0.5;
  });
  const requiredInFrame = REQUIRED_LANDMARKS.every((id) => {
    const point = normalized[id];
    return point && point.x >= 0 && point.x <= 1 && point.y >= 0 && point.y <= 1;
  });
  const captureIssue = !requiredInFrame ? 'OUT_OF_FRAME' : !requiredVisible ? 'SEVERE_OCCLUSION' : null;
  return { frame_index: frameIndex, t_ms: tMs, landmarks, detected: true, capture_issue: captureIssue };
}

function paintOverlay(
  canvas: HTMLCanvasElement,
  width: number,
  height: number,
  landmarks: Array<{ x: number; y: number; visibility?: number }> | undefined,
): void {
  const pixelRatio = window.devicePixelRatio || 1;
  const displayWidth = canvas.clientWidth;
  const displayHeight = canvas.clientHeight;
  if (!displayWidth || !displayHeight) return;
  if (
    canvas.width !== Math.round(displayWidth * pixelRatio) ||
    canvas.height !== Math.round(displayHeight * pixelRatio)
  ) {
    canvas.width = Math.round(displayWidth * pixelRatio);
    canvas.height = Math.round(displayHeight * pixelRatio);
  }
  const context = canvas.getContext('2d');
  if (!context) return;
  context.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);
  context.clearRect(0, 0, displayWidth, displayHeight);
  if (!landmarks?.length || !width || !height) return;
  // Match the video's centered object-fit: contain before CSS mirrors both layers.
  const scale = Math.min(displayWidth / width, displayHeight / height);
  const x = (id: number) => displayWidth / 2 + (landmarks[id].x - 0.5) * width * scale;
  const y = (id: number) => displayHeight / 2 + (landmarks[id].y - 0.5) * height * scale;
  const visible = (index: number) => landmarks[index] && (landmarks[index].visibility ?? 1) >= 0.3;
  context.lineWidth = 3;
  context.strokeStyle = '#86efcf';
  for (const [from, to] of CONNECTIONS) {
    if (!visible(from) || !visible(to)) continue;
    context.beginPath();
    context.moveTo(x(from), y(from));
    context.lineTo(x(to), y(to));
    context.stroke();
  }
  context.fillStyle = '#ffffff';
  for (const index of REQUIRED_LANDMARKS) {
    if (!visible(index)) continue;
    context.beginPath();
    context.arc(x(index), y(index), 4, 0, Math.PI * 2);
    context.fill();
  }
}

function trackingMessage(frame: PoseFrame): PreviewState {
  if (!frame.detected) return 'No pose detected. Move into the camera view.';
  return frame.capture_issue
    ? 'Keep your shoulders, elbows, wrists, and hips visible.'
    : 'Tracking body landmarks.';
}

export function CameraStage({
  idleTitle = 'Camera preview will appear here',
  idleDescription = 'Camera starts only when you choose to begin. Video stays on this device and is not stored.',
  cameraStream,
  framingProtocolRevision,
  requestCameraStream,
  onPoseFrame,
  onCameraMetadata,
  onTrackingStateChange,
}: CameraStageProps) {
  const stageRef = useRef<HTMLDivElement>(null);
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const adapterRef = useRef<MediaPipePoseAdapter | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const ownsStreamRef = useRef(false);
  const cameraLeaseRef = useRef<AbortController | null>(null);
  const animationRef = useRef<number | null>(null);
  const generation = useRef(0);
  const onPoseFrameRef = useRef(onPoseFrame);
  const onCameraMetadataRef = useRef(onCameraMetadata);
  const onTrackingStateChangeRef = useRef(onTrackingStateChange);
  const localCameraStreamRef = useRef(cameraStream);
  const requestCameraStreamRef = useRef(requestCameraStream);
  const [tracking, setTracking] = useState(false);
  const [loading, setLoading] = useState(false);
  const [fullscreen, setFullscreen] = useState(false);
  const [fullscreenError, setFullscreenError] = useState(false);
  const [angles, setAngles] = useState<ReturnType<typeof previewArmAngles>>([null, null]);
  const [fault, setFault] = useState<CaptureFault | null>(null);
  const [previewState, setPreviewState] = useState<PreviewState>(
    'No pose detected. Move into the camera view.',
  );

  useEffect(() => {
    onPoseFrameRef.current = onPoseFrame;
    onCameraMetadataRef.current = onCameraMetadata;
    onTrackingStateChangeRef.current = onTrackingStateChange;
    localCameraStreamRef.current = cameraStream;
    requestCameraStreamRef.current = requestCameraStream;
  }, [cameraStream, onCameraMetadata, onPoseFrame, onTrackingStateChange, requestCameraStream]);

  const release = useCallback((updateUi: boolean) => {
    generation.current++;
    cameraLeaseRef.current?.abort();
    cameraLeaseRef.current = null;
    if (animationRef.current !== null) cancelAnimationFrame(animationRef.current);
    animationRef.current = null;
    adapterRef.current?.close();
    adapterRef.current = null;
    if (ownsStreamRef.current) streamRef.current?.getTracks().forEach((track) => track.stop());
    ownsStreamRef.current = false;
    streamRef.current = null;
    if (videoRef.current) videoRef.current.srcObject = null;
    if (canvasRef.current) {
      const context = canvasRef.current.getContext('2d');
      context?.clearRect(0, 0, canvasRef.current.width, canvasRef.current.height);
    }
    if (updateUi) {
      setTracking(false);
      setLoading(false);
      onTrackingStateChangeRef.current?.('idle');
    }
  }, []);

  const stop = useCallback(() => {
    release(true);
    setFault(null);
    setAngles([null, null]);
    setPreviewState('No pose detected. Move into the camera view.');
  }, [release]);

  const start = useCallback(async () => {
    if (tracking || loading) return;
    const run = ++generation.current;
    setFault(null);
    setLoading(true);
    onTrackingStateChangeRef.current?.('loading');
    let stream: MediaStream | null = null;
    try {
      const existingStream = localCameraStreamRef.current;
      if (existingStream) {
        stream = existingStream;
        ownsStreamRef.current = false;
      } else if (requestCameraStreamRef.current) {
        const lease = new AbortController();
        cameraLeaseRef.current = lease;
        stream = await requestCameraStreamRef.current(lease.signal);
        if (run !== generation.current) return;
        ownsStreamRef.current = false;
      } else {
        if (!navigator.mediaDevices?.getUserMedia)
          throw new DOMException('Camera API unavailable', 'NotFoundError');
        stream = await navigator.mediaDevices.getUserMedia({
          audio: false,
          video: {
            facingMode: 'user',
            width: { ideal: 640 },
            height: { ideal: 480 },
            frameRate: { ideal: 30, max: 30 },
          },
        });
        if (run !== generation.current) {
          stream.getTracks().forEach((track) => track.stop());
          return;
        }
        ownsStreamRef.current = true;
      }
      streamRef.current = stream;
      const video = videoRef.current;
      if (!video) throw new DOMException('Video preview unavailable', 'NotFoundError');
      video.srcObject = stream;
      await video.play();
      if (run !== generation.current) return;
      onCameraMetadataRef.current?.({
        device_pseudonym: null,
        resolution:
          video.videoWidth > 0 && video.videoHeight > 0
            ? { width: video.videoWidth, height: video.videoHeight }
            : null,
        mirrored: true,
        requested_fps: 30,
        pipeline_version: PERCEPTION_PIPELINE_VERSION,
        framing_protocol_revision: framingProtocolRevision ?? null,
      });
      const modelPath = `${import.meta.env.BASE_URL}models/pose_landmarker_lite.task`;
      try {
        const created = await MediaPipePoseAdapter.create(modelPath);
        if (run !== generation.current) {
          created.close();
          return;
        }
        adapterRef.current = created;
      } catch {
        throw new DOMException('Pose model unavailable', 'ModelUnavailableError');
      }
      const adapter = adapterRef.current;
      if (!adapter) throw new DOMException('Pose model unavailable', 'ModelUnavailableError');
      setLoading(false);
      setTracking(true);
      onTrackingStateChangeRef.current?.('tracking');
      const origin = performance.now();
      let lastVideoTime = -1;
      let lastFrameIndex = -1;
      let lastAngleUpdate = -Infinity;
      const loop = (now: number) => {
        const currentVideo = videoRef.current;
        const canvas = canvasRef.current;
        if (!currentVideo || !canvas || !adapterRef.current) return;
        if (
          currentVideo.readyState >= HTMLMediaElement.HAVE_CURRENT_DATA &&
          now >= origin &&
          currentVideo.currentTime !== lastVideoTime &&
          Math.round((now - origin) / SAMPLE_INTERVAL_MS) > lastFrameIndex
        ) {
          const tMs = now - origin;
          const frameIndex = Math.round(tMs / SAMPLE_INTERVAL_MS);
          lastVideoTime = currentVideo.currentTime;
          lastFrameIndex = frameIndex;
          let poseFrame: PoseFrame;
          try {
            const result = adapter.detectForVideo(currentVideo, now);
            const imageLandmarks = result.landmarks[0];
            const worldLandmarks = result.worldLandmarks[0];
            poseFrame = makePoseFrame(frameIndex, tMs, imageLandmarks, worldLandmarks);
            if (tMs - lastAngleUpdate >= 100 || !poseFrame.detected) {
              lastAngleUpdate = tMs;
              const visible = poseFrame.landmarks.filter(({ id }) => {
                if (!REQUIRED_LANDMARKS.includes(id)) return false;
                const p = imageLandmarks?.[id];
                return (
                  p &&
                  (p.visibility ?? 0) >= 0.5 &&
                  (p.presence ?? 1) >= 0.5 &&
                  p.x >= 0 &&
                  p.x <= 1 &&
                  p.y >= 0 &&
                  p.y <= 1
                );
              });
              setAngles(previewArmAngles(visible));
            }
            paintOverlay(canvas, currentVideo.videoWidth, currentVideo.videoHeight, imageLandmarks);
          } catch {
            paintOverlay(canvas, currentVideo.videoWidth, currentVideo.videoHeight, undefined);
            setAngles([null, null]);
            poseFrame = {
              frame_index: frameIndex,
              t_ms: tMs,
              landmarks: [],
              detected: false,
              capture_issue: 'POSE_INFERENCE_FAILED',
            };
          }
          setPreviewState(trackingMessage(poseFrame));
          onPoseFrameRef.current?.(poseFrame);
        }
        animationRef.current = requestAnimationFrame(loop);
      };
      animationRef.current = requestAnimationFrame(loop);
    } catch (error) {
      if (run !== generation.current) return;
      cameraLeaseRef.current?.abort();
      cameraLeaseRef.current = null;
      if (ownsStreamRef.current) stream?.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
      adapterRef.current?.close();
      adapterRef.current = null;
      if (videoRef.current) videoRef.current.srcObject = null;
      ownsStreamRef.current = false;
      const nextFault: CaptureFault =
        error instanceof DOMException && error.name === 'ModelUnavailableError'
          ? 'MODEL_UNAVAILABLE'
          : captureFault(error);
      setFault(nextFault);
      setLoading(false);
      setTracking(false);
      onTrackingStateChangeRef.current?.('error', nextFault);
    }
  }, [framingProtocolRevision, loading, tracking]);

  useEffect(() => () => release(false), [release]);

  useEffect(() => {
    function syncFullscreen() {
      setFullscreen(document.fullscreenElement === stageRef.current);
      setFullscreenError(false);
    }
    document.addEventListener('fullscreenchange', syncFullscreen);
    return () => document.removeEventListener('fullscreenchange', syncFullscreen);
  }, []);

  async function toggleFullscreen() {
    const stage = stageRef.current;
    if (!stage) return;
    setFullscreenError(false);
    try {
      if (document.fullscreenElement === stage) {
        await document.exitFullscreen();
      } else {
        await stage.requestFullscreen();
      }
    } catch {
      setFullscreenError(true);
    }
  }

  return (
    <div ref={stageRef} className="rv-camera-stage" aria-label="Local camera pose tracking">
      <div className="rv-camera-stage__toolbar">
        <div className="rv-camera-stage__status" role="status">
          <span className={tracking ? 'is-live' : ''} aria-hidden="true" />
          {tracking ? 'Camera live' : loading ? 'Connecting…' : 'Camera off'}
        </div>
        <button
          className="rv-camera-stage__button rv-camera-stage__button--icon"
          type="button"
          aria-label={fullscreen ? 'Exit fullscreen' : 'Fullscreen'}
          title={fullscreen ? 'Exit fullscreen' : 'Fullscreen'}
          onClick={() => void toggleFullscreen()}
        >
          {fullscreen ? <Minimize aria-hidden="true" /> : <Maximize aria-hidden="true" />}
        </button>
      </div>
      <div className="rv-camera-stage__viewport">
        <video
          ref={videoRef}
          className={`rv-camera-stage__video${tracking ? ' is-active' : ''}`}
          muted
          playsInline
          aria-label="Live camera preview"
        />
        <canvas ref={canvasRef} className="rv-camera-stage__overlay" aria-hidden="true" />
        {!tracking && (
          <div className="rv-camera-stage__idle">
            <span className="rv-camera-stage__icon">
              <CameraOff aria-hidden="true" />
            </span>
            <p className="rv-camera-stage__title">{fault ? 'Camera setup needs attention' : idleTitle}</p>
            <p className="rv-camera-stage__text">{fault ? faultText(fault) : idleDescription}</p>
          </div>
        )}
      </div>
      <div className="rv-camera-stage__footer">
        {tracking && (
          <div className="rv-camera-stage__angles" role="group" aria-label="Live upper-arm angle estimates">
            <p className="rv-camera-stage__caption">Upper-arm angle</p>
            <dl>
              <div>
                <dt>Left arm</dt>
                <dd className={angles[0] === null ? 'is-unavailable' : undefined}>
                  {angles[0] === null ? 'No reading' : `${angles[0]}°`}
                </dd>
              </div>
              <div>
                <dt>Right arm</dt>
                <dd className={angles[1] === null ? 'is-unavailable' : undefined}>
                  {angles[1] === null ? 'No reading' : `${angles[1]}°`}
                </dd>
              </div>
            </dl>
          </div>
        )}
        <div className="rv-camera-stage__controls">
          <p role="status">
            {fullscreenError
              ? 'Fullscreen is unavailable in this window.'
              : tracking
                ? previewState
                : loading
                  ? 'Allow camera access if prompted.'
                  : 'Video stays on this device.'}
          </p>
          {tracking || loading ? (
            <button className="rv-camera-stage__button" type="button" onClick={stop}>
              <Square aria-hidden="true" /> {loading ? 'Cancel camera setup' : 'Stop tracking'}
            </button>
          ) : (
            <button
              className="rv-camera-stage__button rv-camera-stage__button--primary"
              type="button"
              onClick={() => void start()}
            >
              <Camera aria-hidden="true" /> {fault ? 'Try again' : 'Start camera'}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
