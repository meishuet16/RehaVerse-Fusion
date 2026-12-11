# ml/datasets — dataset adapters and validation (P2)

One adapter per dataset that reads **locally stored, permission-verified** files and
returns validated in-memory structures. Data files are never committed: place them in
`ml/data/raw/<dataset>/` (git-ignored) and record provenance, licence/permission ID,
version and checksum in the run manifest.

- KIMORE Exercise 1 — Kinect skeleton sequences, recording-level cTS labels (primary).
- UI-PRMD raw m07 — correct/suboptimal labels (approved fallback; also P3's rule study).

Phase 0: no adapters, no downloads. Restricted datasets must not be downloaded in CI.
