# Perception (frontend) — owner P3

Webcam framing, MediaPipe Tasks Vision pose landmarking, tracking-quality messages
and fault messages shown inside the capture workflow.

**P3 local implementation:** `CameraStage` requests camera access only after an
explicit button press, runs the bundled local Lite pose model in the browser, draws a
temporary tracking overlay, and emits timestamped `PoseFrame`s through `onPoseFrame`.
The component accepts a P1-owned `cameraStream` or `requestCameraStream` so it can
reuse the capture controller's stream instead of opening a second camera stream.
For `requestCameraStream`, P1 receives an `AbortSignal` for the stage's lease.
P1 must release that lease on abort, including when acquisition resolves late,
and stop tracks only when no other consumer needs them. A directly supplied
`cameraStream` remains owned by P1 and is never stopped by the stage.

Planned responsibilities (see `_requirements/P3_*` and the shared contract):

- The pose model is stored in `public/models/pose_landmarker_lite.task`; the pinned
  MediaPipe WebAssembly runtime is loaded from jsDelivr. Camera frames are processed
  by the browser and are not sent to that runtime or written to disk.
- Errors use `CAMERA_DENIED`, `CAMERA_UNAVAILABLE`, or `MODEL_UNAVAILABLE` and offer
  retry guidance. Undetected frames are emitted with `detected: false` and no landmarks.
- Framing guidance and tracking messages describe landmark visibility, not clinical
  correctness. Stop/unmount closes the landmarker and stops a stream acquired here.
- P1 remains responsible for storing the `PoseFrame`s in the capture workflow and
  attaching camera and pipeline metadata to the enclosing `PoseSequence`.

Public surface: `index.ts`. Other features must not import internal files.
