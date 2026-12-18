# Data sheet · P2

**Phase C update, 18 December 2026.** [Raw m07 fallback and reproduction](PHASE_C.md)
supersedes earlier modelling restrictions for the pinned A5 snapshot only. Local training
used m07-pddl-raw-v1 under the documented PDDL basis. KIMORE and publication remain blocked.
The B3 mm metadata changed to source units. Use the Phase C fingerprint for new splits.

## B3 · 18 December 2026 · current audit

KIMORE Es1 has 78 subject folders, 78 Foglio1 workbooks and 81 matched CSV pairs.
Read B2 (cell B, row 2) directly as clinical TS Ex#1, keyed by A2 and exercise.
The other four TS and five each PO and CF fields are separate. No trial key, score
calculation or inferred range. The 77 numeric cells include conflicting identities.
One folder lacks a matching subject row, zero rows refer outside the cohort.
After cross-workbook checks, first exclusions across 81 streams are 6 ambiguous
(three repeats), 1 path mismatch, 1 conflicting label, 1 empty target and 2 further
malformed pairs. That leaves **70 structural candidates**, zero validated trial labels.
All 78 parseable streams have distinct XYZ content. Three pairs have concatenated rows,
including one repeat. See B2 below for all channel offsets and overlapping counts.
Keep XYZ in source units and the fourth fields opaque. Preserve integer ticks and skip only
paired blank lines. No conversion to seconds, tracking mask or gap repair is justified yet.

UI-PRMD has 200 matched positions/angles pairs, 14,553 original frames, no structural
exclusions. Paper units conflict with observed scale. The B2 mm field records the paper
claim only. Use [B3 geometry and fingerprints](HANDOFF.md) for the current interpretation.

## Earlier records

Use data_inventory.csv and DATA_ACCESS_AND_PROVENANCE.md for the source ledger.
See the B2 sections below for observed file counts. Earlier expectations are historical.
Keep KIMORE as primary until permission, cTS or grouping failure is established.
The fallback decision does not remove the raw m07 rule comparison.

| Local field | Meaning and verification |
|---|---|
| dataset, dataset_version, exercise_id | Confirm release and exercise with the author archive. Es1 was confirmed in the Drive snapshot. |
| recording_key, subject_key | Unique recording, stable dataset-scoped pseudonym. Source IDs and paths remain local. Hashing low-entropy IDs does not anonymise them. |
| data, layout | Original time × channel array, joint-major component order, quantity, units and source. No webcam conversion. |
| timestamps_s, sample_rate_hz, n_frames | Prefer original monotonic seconds. Otherwise require documented uniform sampling. Elapsed span is (N−1)/Hz. |
| label_kind, label | One verified recording cTS or one m07 episode class. Confirm subject and recording linkage. No directory-order inference. |
| status, reason, detail | First exclusion drives counts. Remaining causes retained locally. No missing targets or repaired joint order. |
| numeric_sha256, fingerprint | Detect duplicate arrays and changed accepted data, timebase, version, labels or inclusion settings. Archive checksum recorded separately. |
| split_id, split_hash | Join inventory by recording key to the frozen local split. Validation subjects are explicit. Other non-test subjects train. |
| is_synthetic | Fixture provenance. Marked test trees and generated sequences cannot establish real evidence. |

Inclusion-v2 requires every frame valid. There is no partial mask or gap filling.
Reject non-finite samples, missing clocks, non-increasing times and gaps over 250 ms.
Minimum frames are provisional engineering bounds of 30 for KIMORE and 10 for m07.
Exclude duplicate keys and duplicate surviving arrays. Preserve source originals.
Audit missing files against a verified release list before any reported run.

Preferred channels are left and right arm angle relative to torso and torso lean relative to
verified vertical. No real conversion is registered. Kinect axis order, joint mapping, vertical,
units and time semantics must be established first. Fixture channels c0, c1, c2 carry no
anatomical meaning. Processed Vicon and MM-Fit are excluded from scoring. MOMENT is deferred.

Store data locally with restricted access, separate identity linkage, no raw video,
no cloud upload and no participant-level export. Follow source terms for public archives.
For any future pilot use GATES.md, including deletion of linked artefacts. Publication has
a separate permission registry. Review all aggregates for small cells and re-identification risk.

## Phase B · source claims and file checks still required · 17 December 2026

The [access log](DATA_ACCESS_AND_PROVENANCE.md) records the failed acquisition.
The following comparisons use documentation only. No row of participant data was inspected.

### KIMORE_CTS_REGRESSION · Exercise 1

The proposal needs one clinical total score per two-handed bar-lift recording and
a stable person key across repeats. Neither the source exercise token nor the score
field, scale, granularity or key is confirmed. The generic join in ml/datasets/targets.py
accepts a single recording and single valid target per person for the selected exercise.
Multiple recordings yield AMBIGUOUS_JOIN. This safeguard cannot establish source cardinality.
If repeats exist, require a documented recording or trial identifier on both sides.
Audit unmatched rows in both directions and reject duplicate or conflicting targets.
Do not broadcast a person-level score across repeats. Verify Kinect layout, clock, units,
coordinate frame, joint validity and missing values before revisiting ACCESS_PENDING.

### UIPRMD_M07_BINARY and UIPRMD_M07_RULE_COMPARISON

| Documented expectation | What must be verified against both releases |
|---|---|
| [Authors](https://www.idahofallshighered.org/vakanski/ui-prmd.html) describe segmented ASCII text separated by commas, one episode per file, with movement, subject, episode and quantity tokens. Movement 7 is standing shoulder abduction. | Confirm actual folder hierarchy, delimiter, row lengths and unique episode keys. Select only segmented Kinect positions. Reconcile missing or duplicated episodes and subject identity across both conditions. |
| The authors describe an _inc suffix for suboptimal examples. The provisional adapter requires agreement with the incorrect folder. | Check suffix and folder consistency before applying local codes 0 correct and 1 suboptimal. Include condition in episode identity and keep the same person key across conditions. No specific error labels. |
| [Study](https://doi.org/10.3390/data3010002) describes 22 Kinect joints, millimetres and 30 Hz. | Check joint order, expected 66 position values per frame, missing markers, timing gaps and axis directions. Retain c0/c1/c2 until documented. Actual dimensions, units and timing remain unverified. |

The registry blocks unmarked real input pending verification. Synthetic parser success
cannot clear that gate. The authors' reduced release contains filtered Vicon angles.
Proposal §6.1 reports two aligned and scaled 63 × 229 × 117 arrays. Their dimensions
were not independently rechecked. Neither array is eligible for A3 or A5.

## B2 · observed KIMORE layout · 17 December 2026

The [snapshot](DATA_ACCESS_AND_PROVENANCE.md) contains 78 distinct participant folder
keys, 81 joint CSVs, 81 matching clocks and 78 unique workbook paths. The file is
the recording candidate. Trial identity and any relationship to repetitions remain
unconfirmed. Do not interpret filename dates as a score key.

* Joint and timestamp text is headerless and comma separated. After separately counting
  blank lines, 78 pairs have 100 numeric fields and one time value per row plus a trailing
  empty field. Those pairs are finite, equal in length, have increasing clocks and no
  duplicate parsed joint arrays. Three pairs contain concatenated rows with 200 or 300
  joint values and multiple times. Across all pairs, 77 contain blank lines (8,936 total
  on the joint side) at matching clock positions. No rows were repaired for training.
* One source preproc_Ex1 script indexes XYZ at offsets 1, 5, …, 97 (one-based).
  Order is spine base, spine mid, neck, head, left shoulder/elbow/wrist/hand, right
  shoulder/elbow/wrist/hand, left hip/knee/ankle/foot, right hip/knee/ankle/foot,
  spine shoulder, left hand tip/thumb, right hand tip/thumb. Fourth fields take values
  in {0,1,2}. Confirm tracking-state semantics, valid frames, units, vertical, timestamp
  ticks and gap policy before conversion. Observed median step near 330,000 raw units
  alone cannot establish seconds. This is independent of MediaPipe geometry.
* All 78 XLSX files have one Foglio1 sheet, a header and one subject row, 16 columns.
  Subject ID precedes clinical TS, PO and CF blocks for exercises 1–5. The direct
  clinical TS Ex#1 field is numeric in 77 and empty in one. One workbook disagrees
  with its folder ID. One folder key lacks a score row and one workbook subject key
  appears twice with conflicting Exercise 1 values. No score ID lies outside the folder
  population. There is no trial key.
  No PO/CF substitution, computed total, range check or score duplication was used.
* Screening by first issue leaves six files from three repeated-recording subjects
  ambiguous, one identity mismatch, one missing score and two further malformed pairs
  (the third malformed pair already falls under repeats). The remaining 71 are only
  structural candidates before cross-workbook identity resolution, timing and tracking
  review. All 81 remain withheld. No validated cohort or training eligibility is claimed.

Ask the authors to confirm the score scale and whether clinical TS Ex#1 describes a
specific recording or the exercise overall, supply repeat selection or trial keys and
resolve the identity discrepancy. If only exercise-level scores exist, obtain lecturer
approval for any revised unit before implementation. Keep ACCESS_PENDING and the
existing ambiguity rejection. No score rows were assigned to recordings.

## B2 · Zenodo 23104965 v1.0 raw schema

Both archives contained the expected condition directory (archive stem), Kinect/Positions
and the complete m07 grid. The pattern is m07_sNN_eNN_positions followed by _inc only
in Incorrect Segmented Movements, then .txt. The same ten subject tokens occur under
both conditions with ten episodes each. Group by subject across conditions, distinguish
recordings by subject, episode and condition. Binary codes are 0 correct, 1 suboptimal.
No error subtype is observed.

All 200 files were ASCII comma-delimited numeric rows with 66 values, 45–165 frames
per file and 14,553 frames total. The extracted files occupy 9,211,074 bytes. No missing
grid entries, duplicate arrays, label conflicts, short recordings or non-finite values
were detected. All 200 passed structural inclusion-v2, none are cleared for modelling.
There is no timestamp column to check actual frame drops. Use the documented nominal
30 Hz and millimetres only within the source assumptions.

[Table 2 and §3](https://www.mdpi.com/2306-5729/3/1/2) define the order encoded in
KINECT_JOINTS. Waist is absolute in the sensor frame. Other positions are parent-relative.
Do not subtract them as if they were global landmarks. Keep c0/c1/c2 pending confirmation
of axis order, handedness, vertical and parent-frame reconstruction. Only then validate
arm-to-torso angles and trunk lean, including active side (paper Table 4). The 128-step
pipeline remains unchanged. No anatomical features were derived from arbitrary columns.

Raw inclusion fingerprint from the isolated audit
`c1f2430e9ad45aec14633dbdea6ff06cbeea3efa3ab52c95ebd8023564b0d87a`.
Recompute after any change to the eligible input or channel interpretation.
