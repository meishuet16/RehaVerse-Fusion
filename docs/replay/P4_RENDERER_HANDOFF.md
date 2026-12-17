# P4 renderer boundary for P1 — proposed, 13 December 2026

Optional 3D belongs to P1 subject to team confirmation; P4 does not implement it.
No refactor needed: originalTimeline.originalFrameAt and phaseTimeline.resolvePhasePath
already select frames independently of SkeletonViewport/DualSkeletonPreview. Shared
PlaybackClock/useReplayClock provides play/pause/restart/seek/speed/cleanup. P1 can
consume selected reference/attempt frames; never run another alignment or clock.
DisplayFrame retains original frameId,tMs,usable,continuousFromPrevious and supplied
point IDs/x/y/usability. Current private2D display space is0–100, not WORLD_M.
Existing synthetic drawing IDs are NOT MediaPipe skeleton indices. P3 actual IDs:
shoulders11/12,elbows13/14,wrists15/16,hips23/24. Projection, axes, mirrored display,
edge mapping and any world renderer contract still require P1/P3 approval. Keep
world coordinates and original times immutable; never silently normalize each frame.
Original mode uses elapsed capture time, separate end times, exact observed frames,
no interpolation across missing/invalid/explicit or >250ms gaps. Last usable source
frame may remain at its end; no time stretching. Phase uses original-ID pairs,
repeated mappings permitted, missing endpoints rejected, gap transitions labelled.
The250ms bound is provisional and must match approved source policy. Null frame
means unavailable, not an identical pose. Any optional rendering interpolation must
be explicitly rendering-only, gated, and must not cross gaps or alter measurements.
No assets, rigging, bone mapping, Three.js code or shared frontend change added.
2D regressions remain mandatory. Production integration/C0 ownership decisions open.
