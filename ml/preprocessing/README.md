# ml/preprocessing (P2)

`transforms.py` (`prep-v1`): input checks, linear resampling to 128 steps (original frame
count and duration kept), optional joint re-centring (off by default, because the coordinate
frames are unverified), and a per-channel scaler fitted on training recordings only. Non-finite
values are rejected, not interpolated. Fitted state is saved as JSON under the ignored
`ml/artifacts/`. No DTW alignment.
