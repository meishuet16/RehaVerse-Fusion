import { FilesetResolver, PoseLandmarker } from '@mediapipe/tasks-vision';

const WASM_ROOT = 'https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@1.3.0/wasm';
export const PERCEPTION_PIPELINE_VERSION = 'mediapipe-tasks-vision-1.3.0/pose-landmarker-lite-f16-v1';
/** The coordinate convention of the landmarks this adapter's output is stored in (MediaPipe world metres). */
export const PERCEPTION_COORDINATE_VERSION = 'mediapipe-world-m-v1';

/** A small adapter around the pinned MediaPipe Tasks Vision pose model. */
export class MediaPipePoseAdapter {
  private readonly landmarker: PoseLandmarker;

  private constructor(landmarker: PoseLandmarker) {
    this.landmarker = landmarker;
  }

  static async create(modelAssetPath: string): Promise<MediaPipePoseAdapter> {
    const vision = await FilesetResolver.forVisionTasks(WASM_ROOT);
    const landmarker = await PoseLandmarker.createFromOptions(vision, {
      baseOptions: { modelAssetPath },
      runningMode: 'VIDEO',
      numPoses: 1,
      minPoseDetectionConfidence: 0.5,
      minPosePresenceConfidence: 0.5,
      minTrackingConfidence: 0.5,
      outputSegmentationMasks: false,
    });
    return new MediaPipePoseAdapter(landmarker);
  }

  detectForVideo(video: HTMLVideoElement, timestampMs: number) {
    return this.landmarker.detectForVideo(video, timestampMs);
  }

  close(): void {
    this.landmarker.close();
  }
}
