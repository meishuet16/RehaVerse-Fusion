# ml/training (P2)

Training scripts read a config from `ml/configs/`, a fixed split manifest and a seed,
and write an immutable run directory under `ml/artifacts/<run_id>/` (git-ignored) with
a `manifest.json` validated by `common.manifest`. Early stopping uses training-fold
participants only. Phase 0: empty — no training has been run.
