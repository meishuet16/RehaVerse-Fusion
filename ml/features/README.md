# ml/features (P2)

`movement.py` (`feat-v1`) holds offline research features for the Ridge and feature-classifier
baselines. They are computed from dataset joint positions and are separate from P3's production
webcam features.

Per selected joint: `excursion`, `path_length` and `temporal_sd`, in source units. Plus
`duration_s` when the dataset documents its sample rate. Joint angles, trunk deviation and
smoothness are excluded until the axis and timing semantics are verified. Features never use
identifiers, labels, group or diagnosis, or statistics from other recordings.

| Schema | Joints | Size |
|---|---|---|
| UI-PRMD m07 | left/right forearm, left/right hand (Table 2) | 13 |
| KIMORE | none yet; the layout is unverified, so `schema_for` raises | – |

Model inputs differ by design: the baselines see no input, the feature models see these
vectors, and the CNN sees resampled sequences (`preprocessing/`). All of them use the same
eligible population and the same outer folds.
