# ml/datasets — dataset adapters and validation (P2)

One adapter per dataset that reads **locally stored, permission-verified** files and
returns validated in-memory structures. Data files are never committed: place them in
`ml/data/raw/<dataset>/` (git-ignored) and record provenance, licence/permission ID,
version and checksum in the run manifest.

- KIMORE Exercise 1 — Kinect skeleton sequences, recording-level cTS labels (primary).
- UI-PRMD raw m07 — correct/suboptimal labels (approved fallback; also P3's rule study).

Paths resolve through `common/data_workspace.py` (`REHAVERSE_ML_DATA_ROOT` overrides
`ml/data`). No adapters and no downloads yet: access is pending (see
`docs/experiments/p2/DATA_ACCESS_AND_PROVENANCE.md`). Restricted datasets must not be downloaded in CI.
