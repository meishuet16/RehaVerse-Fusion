# Pose Landmarker model asset

`pose_landmarker_lite.task` is the MediaPipe Pose Landmarker Lite bundle used for
on-device webcam inference. Source: [Google MediaPipe model storage](https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task).

- Model: `pose_landmarker_lite`, float16, model version 1
- SHA-256: `59929e1d1ee95287735ddd833b19cf4ac46d29bc7afddbbf6753c459690d574a`
- The pinned MediaPipe WebAssembly runtime is loaded from jsDelivr; no camera image
  or landmark payload is sent to that CDN.
- The application runs inference in the browser. Camera frames are not uploaded or
  written to disk by the perception component.
