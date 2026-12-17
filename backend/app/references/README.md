# backend/app/references — owner P1 (Wong Jia Hui)

Exercise catalogue and reference revisions.

- A supervisor submits a landmark sequence with provenance; it must pass P3's quality gate
  (and, for camera input, declare the verified capture cadence) to be stored as `DRAFT`.
- Only the supervisor who created a revision can approve or withdraw it. An approved revision
  is immutable (database trigger); a change is a new revision number.
- Trainees see the latest approved revision per reference, for the selected exercise, under
  the current quality policy version. New sessions reject stale or withdrawn revisions.
- `up_vector` is the calibrated vertical. Without it trunk lean is unavailable, so analyses
  against that revision end as `ANALYSIS_INCOMPLETE`.

`sequences.py` holds the input bounds and the thin mapping from the shared v1 `Sequence` to
the `PoseSequence` model that P3 and P4 consume.
