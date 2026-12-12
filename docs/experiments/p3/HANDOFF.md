# P3 perception and rule comparison · 13 December 2026

Work based on main 914e195. The components below are available for integration.
A2 joint acceptance, A3 held-out evaluation and camera calibration remain open.

## Capture and session integration for P1

1. Pass the approved profile revision as `framingProtocolRevision` to CameraStage,
   reuse the session stream, and retain onCameraMetadata and every onPoseFrame.
   The preview mirrors the display only. Anatomical left/right indices are shoulders
   11/12, elbows 13/14, wrists 15/16 and hips 23/24. Image coordinates drive the
   overlay. Store original WORLD_M coordinates with relative milliseconds.
2. Validate reference approval, revision, exercise binding and repetition boundaries.
   Call `prepare_pair(reference, attempt, exercise_id, feature_config=profile)` from
   app.perception. Supply the approved calibrated up vector. A camera tilt change
   requires a revised profile. Forward raise needs a view exposing forward motion
   and abduction needs a view exposing lateral motion. Angles alone cannot identify the exercise.
3. Inspect both quality results and pair.reasons before continuing. Current camera
   defaults require a declared 30 Hz schedule, matching framing and pipeline revisions.
   A requested frame rate alone cannot establish the actual capture rate.
   Keep failed detections and inferred missing slots in the denominator.
   The v0.3 draft rejects gaps over 250 ms including leading and trailing gaps.
   At least 30 usable samples, 1 s valid span and 80% usable slots are required.
   Visibility and supplied presence must reach 0.5. Degenerate arm or torso geometry
   invalidates a sample. These engineering values await P1 calibration.
4. Pass pair.reference_angles and pair.attempt_angles to P4. Rows retain frame_index,
   t_ms, valid, angles_deg and extractor_version. Invalid rows carry null angles.
   Preserve skipped indices. P4 measures pause on original timing before alignment.
5. Call `fuzzy, crisp = pair.priorities(pause)` with P4's PauseResult. An unavailable
   pause, rejected pair or missing calibrated lean withholds priority. Only a measured
   zero means no pause. P1 maps the results into Analysis and can render
   `<PerceptionResult analysis={analysis} />` from the perception module.
   The shared page and session route still need wiring.

## Design notes

Arm angle is the angle between shoulder-to-elbow and shoulder-centre-to-hip-centre.
For each side, excursion is P95 minus P05 of usable original angles. The maximum
nonnegative reference shortfall determines the reported side and both displayed
excursions. Ties follow active side order. Tilt is P95 absolute torso tilt from
calibrated vertical. Reference tilt and signed difference remain separate.
Viewpoint, camera roll and landmark noise can change these estimates.

[Rule table](../../../backend/app/perception/configs/fuzzy_rules_default.json) and
[crisp thresholds](../../../backend/app/perception/configs/crisp_thresholds.json)
are provisional. Mamdani uses minimum firing and clipping, maximum aggregation
and a discrete centroid. Only the category goes to the user. Expected pure examples
in degrees, degrees and milliseconds are (0,0,0) LOW R001, (30,0,0) MEDIUM R019
and (30,15,0) HIGH R025. These are design expectations.

## A3 protocol for P2

[Data handoff](../p2/HANDOFF.md) records blocked access. No real metrics are available.
Use the verified raw m07 position loader, inclusion-v2 and frozen subject folds.
Keep the dataset fingerprint, split hash, seed, commit, joint profile and configuration
hashes with the restricted run. Check all subjects against the manifest before scoring.

- Call `app.perception.m07.raw_geometry` on eligible original XYZ frames with verified
  LEFT and RIGHT (shoulder, elbow, hip) IDs and dataset vertical. Missing or invalid
  geometry yields None. Retain exclusions as Episode rows with null values and reason.
- Supply one Episode per unique trial to `compare_m07`. Label 0 denotes correct and
  1 suboptimal, pending release confirmation. Fold is the held-out fold of the subject.
  The comparison rejects repeated keys and subjects assigned to multiple folds.
- Each fold uses the correct training medoid in left excursion, right excursion and
  absolute lean (Euclidean degrees, key tie-break). Both methods use the same
  reference and fixed defaults with zero tuning. No pause is imputed.
- Keep returned trial rows local. Review fold and pooled summaries. MEDIUM and HIGH
  count as flags. False flags divide by assessed correct trials, misses by assessed
  suboptimal trials. Coverage divides assessed by attempted. Empty denominators
  stay null. Review failure cases before making any performance claim.

## Remaining evidence

P1/P3 need permitted calibration and fault runs for both exercises, including
occlusion, camera refusal, framing, viewpoint/noise and always-score comparison.
P3/P4 need shared landmark fixtures and original-time integration evidence.
P2's interim Watch decision is NO_GO pending the 21 December joint review.
No device measurements or consent approval are recorded here.
