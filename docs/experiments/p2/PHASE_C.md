# Phase C · Real raw m07 experiments · 18 December 2026

P2 Lee Mei Shuet · issue #1 · [Machine-readable snapshot](phase_c_readiness.json)

## Dataset decision before fitting

The submitted proposal §5 and A5 specify raw m07 binary classification when KIMORE
cannot be used. The proposed v0.2 D01 and D05 describe recording-level linkage
and the same fallback. No pilot, RGB acquisition or clinical scoring was involved.

**KIMORE_CTS_REGRESSION — BLOCKED.** Reproduced the [B3 manifest and first exclusions](DATA_SHEET.md)
on 78 folders and 81 streams. [Capecci et al., Figure 2 and results](https://doi.org/10.1109/TNSRE.2019.2923060)
ask clinicians to score the complete exercise across repetitions. The ten item scores
form cTS. Their group comparisons (including Mann–Whitney) and Spearman associations
do not supply a trial key. The direct Exercise 1 workbook total has no recording ID.
Even a single available stream does not verify complete coverage of the scored set.
No trial targets assigned. Six streams remain ambiguous and 70 structural candidates
remain after all first exclusions. The time units and tracking fields remain unresolved.

A subject–exercise analysis could use one outcome per person and an explicitly
aggregated representation of the assessed repetitions. First establish which streams
belong to the assessment, resolve identity conflicts and define coverage, repeat
aggregation and timing. Confirm the revised analysis unit with the team before
substituting it for the recording-level protocol. No regression runs attempted.

**UIPRMD_M07_BINARY — READY for local A5.** [Zenodo v1.0](https://zenodo.org/records/23104965),
[PDDL and B3 archive checks](DATA_ACCESS_AND_PROVENANCE.md). Both segmented archive
digests and every extracted position file matched. All 200 episodes from ten healthy
participants passed inclusion-v2. No duplicate keys, duplicate samples, label conflicts,
missing channels, short files or non-finite values. No exclusions. Correct = 0 and
suboptimal = 1. No subtype, severity or diagnostic interpretation.

[Section 3 of the paper](https://doi.org/10.3390/data3010002) describes absolute waist
and parent-relative joint positions. These 66 export components are not global points.
Rotation is necessary for anatomical reconstruction. A5 treats each component as a
consistent numeric channel, with no rotation, distances, global recentering, mirroring,
active-arm selection or gravity assumption. Changing metadata from mm to source units
changes the B3 fingerprint without altering any sample. Use the new fingerprint below.
Uniform frame timing is nominal 30 Hz. Drops cannot be verified. Channel-wise statistics
and resampling require consistent order, not a physical scale. Export noise, duration,
session and segmentation cues may correlate with condition. Participant isolation
tests transfer within this small acquisition protocol only.

**A3 — CONDITIONAL.** Christ owns the separate geometry and reference configuration.
The [B3 handoff](HANDOFF.md) still applies to reconstruction. Verify identical eligibility
and split hash before sharing the local split for A3. No A3 outcome claimed.

## Frozen experiment

- Dataset SHA-256 `b500a65a851868b563213f93670c43ae5b5adba45b89ef9fd2983a12eb34fcae`
- Split SHA-256 `9bb98d5ad0c2588db81088e5a8e7d34fd0c62cb614d2d540532448012c556c46`
- Seed 3103. Each of five outer tests contains two participants and 40 episodes
  (20 per class). Eight participants remain in training. All episodes of each person
  stay together. The CNN fits on six and validates on two. No outer-test selection.
- Majority uses training counts with ties to 0. Logistic regression has fixed C=1,
  no search. StandardScaler fits on the outer training rows. feat-v2 has five
  original-frame statistics per channel and nominal elapsed duration (331 features).
- Scratch CNN input [batch,66,128]. Linear prep-v2 resampling and channel scaling
  fitted only on inner training. Conv32 k5, ReLU, max pool, Conv64 k3, ReLU,
  global average and one logit. BCEWithLogitsLoss, Adam 0.001, explicit non-bias
  L2 0.0001, batch 16, cap 100, patience 10, minimum improvement 0.0001.
  Fold seeds 3103–3107. Positive logit predicts 1.
- Clean training commit e53b9390687bd3defadbc6882e8b3505e72ad3f7. Python 3.14.3,
  NumPy 2.5.5, scikit-learn 1.10.0, PyTorch 2.15.0+cpu, two threads.
  Deterministic kernels requested with warnings. Library, hardware and floating-point
  differences may affect optimization and stopping. No bitwise retraining guarantee.

## Reproduce in PowerShell from ml

Use the full requirements environment and a clean data root. Install the two
segmented ZIPs per [B3 setup](REPRODUCTION.md). Skip audit_m07 on an existing
extraction. Use --init-local-record only on first setup after reviewing the source
basis. It refuses to overwrite an existing training registry. This internal record
is limited to offline research. Publication remains separately blocked.

```powershell
$py = '.venv/Scripts/python.exe'
$env:OMP_NUM_THREADS = '2'
$env:MKL_NUM_THREADS = '2'
& $py scripts/audit_m07.py
& $py scripts/freeze_m07.py --init-local-record
& $py scripts/freeze_m07.py
& $py scripts/p2_dataset.py validate --dataset uiprmd
& $py scripts/p2_dataset.py inventory --dataset uiprmd
& $py scripts/p2_dataset.py make-folds --dataset uiprmd
& $py scripts/p2_dataset.py check-folds --dataset uiprmd --manifest data/splits/uiprmd_m07_subject5fold_v2.json
& $py training/run_baselines.py --task uiprmd --permission-id m07-pddl-raw-v1 --run-id C-m07-base-v1
& $py training/run_cnn.py --task uiprmd --permission-id m07-pddl-raw-v1 --run-id C-m07-cnn-v1 --folds fold0
& $py training/run_cnn.py --task uiprmd --permission-id m07-pddl-raw-v1 --resume C-m07-cnn-v1
& $py scripts/check_m07_run.py C-m07-base-v1 C-m07-cnn-v1
```

Omit --folds fold0 and the resume command for a single all-fold invocation.
Use fresh IDs for another experiment. Resume requires unchanged ML sources.
The freeze utility checks the archives before first training. Repeating make-folds
preserved the split. Local inventory and splits live under data. Run manifests,
fold timing, tuning, predictions, checkpoints, preprocessing and histories live
under artifacts. Repeating check_m07_run compares the local verification report
including per-fold metrics and file hashes. Run on the original local files for
byte checks. New runs have different timestamps and timings.

**Completion.** Both baselines and the CNN returned 200/200 unique out-of-fold
rows apiece. Zero failed folds. Best/stopped epochs in fold order were 3/13,
2/12, 2/12, 3/13 and 5/15. Baseline replay reproduced labels. Reloading every
checkpoint reproduced classifications and logits within rtol 1e-5, atol 1e-6.
The verifier checked original targets and groups, inner scaler state, repeat
resampling, history, and outer membership. Two checks returned the same local
report SHA-256 `0c12c71b0c6db4cf909fe833da66ee17eeae32abe4a15396f80181728c6a643f`.
No private files are in Git. No API or Research Lab release.

Phase D can use the following local evaluation command after the phase gate.
It has not been run for this checkpoint.

```powershell
& $py scripts/p2_evaluate.py evaluate --runs artifacts/C-m07-base-v1/majority_class artifacts/C-m07-base-v1/logreg artifacts/C-m07-cnn-v1/cnn1d --out artifacts/C-m07-evaluation.json
```
