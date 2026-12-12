# ml/datasets — dataset adapters and validation (P2)

One adapter per dataset that reads **locally stored, permission-verified** files and
returns validated in-memory structures. Data files are never committed: place them in
`ml/data/raw/<dataset>/` (git-ignored) and record provenance, licence/permission ID,
version and checksum in the run manifest.

- KIMORE Exercise 1 — Kinect skeleton sequences, recording-level cTS labels (primary).
- UI-PRMD raw m07 — correct/suboptimal labels (approved fallback; also P3's rule study).

| Module | Purpose |
|---|---|
| `base.py` | `ResearchRecording` (time × channel), channel layout, pseudonymous subject keys, access status |
| `uiprmd.py` | Raw segmented Kinect m07 parser (paper-documented format, unconfirmed against official files) |
| `kimore.py` | Access-pending adapter (no speculative parser) |
| `targets.py` | Explicit subject-level recording-to-target join (cTS) |
| `validation.py` | Inclusion policy `inclusion-v2`, exclusion reasons, dataset fingerprint |
| `inventory.py` | Local per-recording inventory and sanitized aggregate summary |
| `registry.py` | Adapter + validation spec per dataset, from `configs/datasets_v2.json` |
| `synthetic.py` | Development-only synthetic data (never an inventory or a result) |

CLI (run from `ml/`): `python scripts/p2_dataset.py {validate,inventory,publish-summary,make-folds,check-folds} --dataset {kimore,uiprmd,synthetic,synthetic_regression}`.
Exit codes: 0 ok, 2 unavailable, 3 no eligible recordings, 4 split invalid, 5 publication refused.

Paths resolve through `common/data_workspace.py` (`REHAVERSE_ML_DATA_ROOT` overrides
`ml/data`). Access is pending for both datasets (see
`docs/experiments/p2/DATA_ACCESS_AND_PROVENANCE.md`). Restricted datasets must not be downloaded in CI.
