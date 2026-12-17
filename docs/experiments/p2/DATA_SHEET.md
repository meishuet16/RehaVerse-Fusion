# Data sheet · P2

Use data_inventory.csv and DATA_ACCESS_AND_PROVENANCE.md for the source ledger.
No official archives were obtained. No counts are inferred from recruitment numbers.
Keep KIMORE as primary until permission, cTS or grouping failure is established.
The fallback decision does not remove the raw m07 rule comparison.

| Local field | Meaning and verification |
|---|---|
| dataset, dataset_version, exercise_id | Confirm release and exercise with the author archive. Es1 remains a hypothesis. |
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
