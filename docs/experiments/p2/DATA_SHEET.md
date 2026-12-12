# Data sheet · P2

Use data_inventory.csv and §11 of DATA_ACCESS_AND_PROVENANCE.md for the source ledger.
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
