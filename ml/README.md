# ml/ — offline benchmark workspace (owner P2 — Lee Mei Shuet)

Separate research track: the user-facing application never depends on anything here
at runtime, and nothing here reads user sessions.

| Directory | Purpose |
|---|---|
| `datasets/` | Dataset adapters and validation (KIMORE, UI-PRMD) |
| `preprocessing/` | Deterministic, versioned transforms (fit on training folds only) |
| `features/` | Features for the feature-based baselines |
| `models/` | Mean/majority baselines, Ridge, from-scratch 1D CNN |
| `training/` | Config-driven training entry points |
| `evaluation/` | MAE + subject-bootstrap CI, Macro-F1 + class recall, error analysis |
| `configs/` | Experiment configurations (`*.example.json` are shapes only) |
| `common/` | Run-manifest and split-manifest validation (tested) |
| `data/` | **Local only, git-ignored.** Raw and processed datasets |
| `artifacts/` | **Local only, git-ignored.** Run outputs; publish de-identified aggregates via `docs/experiments/` |

## Benchmarks (from the submitted proposal — implemented, not yet run on real data)

- **Primary:** KIMORE Exercise 1, Kinect skeletons, recording-level cTS regression;
  fixed five-fold subject-grouped split; training-fold mean, Ridge, from-scratch 1D CNN;
  MAE with subject-bootstrap CI.
- **Approved fallback:** raw UI-PRMD m07, binary correct/suboptimal; subject-wise evaluation;
  majority, feature-based model, 1D CNN; Macro-F1 and class recall.

Never merge these experiments, never present benchmark scores as user feedback or
clinical performance, and never record metrics for a run that did not complete.

## Setup

Run all commands from `ml/`. Use Python 3.12 or newer. The full stack was verified on 3.14.3
(Windows, CPU), and CI runs 3.13 with the lightweight requirements.

```bash
# Lightweight (CI-equivalent: pytest only, no PyTorch, no datasets)
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements-ci.txt   # Windows
# .venv/bin/python -m pip install -r requirements-ci.txt     # macOS / Linux
.venv/Scripts/python -m pytest

# Full research environment (CPU PyTorch), then the smoke check
.venv/Scripts/python -m pip install -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cpu
.venv/Scripts/python scripts/env_smoke.py
```

## Local data workspace

Datasets are never committed. Each dataset has its own root:

```
ml/data/raw/kimore/      # KIMORE Exercise 1 skeleton + clinical-label files (primary)
ml/data/raw/uiprmd/      # UI-PRMD raw m07 files (fallback)
ml/data/inventory/       # checksum inventories (local only; may contain identifiers)
```

To keep data elsewhere, set `REHAVERSE_ML_DATA_ROOT` to that path or pass `--data-root`.
Never hardcode a machine path. After placing authorized files, fingerprint them with:

```bash
.venv/Scripts/python scripts/data_inventory.py --dataset kimore
```

Access status, terms and provenance are recorded in
[`docs/experiments/p2/DATA_ACCESS_AND_PROVENANCE.md`](../docs/experiments/p2/DATA_ACCESS_AND_PROVENANCE.md).

Status (12 Dec 2026, Phase 07): the full pipeline is implemented and tested on synthetic data:
validation, frozen subject-grouped folds, baselines, scratch CNN, evaluation and fail-closed
publication. Both official archive downloads remain blocked, so **no data has been
downloaded**, no model has been trained on real data and no real metric has been produced.

The full step-by-step guide is in
[`docs/experiments/p2/REPRODUCTION.md`](../docs/experiments/p2/REPRODUCTION.md), and
status, protocol and limitations are in
[`P2_BENCHMARK_REPORT.md`](../docs/experiments/p2/P2_BENCHMARK_REPORT.md).
