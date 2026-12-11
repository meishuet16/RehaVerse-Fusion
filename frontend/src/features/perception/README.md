# Perception (frontend) — owner P3

Webcam framing, MediaPipe Tasks Vision pose landmarking, tracking-quality messages
and fault messages shown inside the capture workflow.

**Phase 0 status:** only the idle `CameraStage` container exists. It never requests
camera access and never renders landmarks.

Planned responsibilities (see `_requirements/P3_*` and the shared contract):

- Request camera permission only after an explicit user action; handle
  `CAMERA_DENIED` / `CAMERA_UNAVAILABLE` with clear retry guidance.
- Run `@mediapipe/tasks-vision` Pose Landmarker locally; emit `PoseFrame`s with
  relative `t_ms`, preserving undetected frames as `detected: false`.
- Framing guidance and live tracking-quality messages (no fabricated landmarks).
- Never upload raw frames or video; only timestamped landmarks go to the API.

Public surface: `index.ts`. Other features must not import internal files.
