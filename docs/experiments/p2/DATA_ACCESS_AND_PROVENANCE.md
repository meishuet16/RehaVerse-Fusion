# P2 data access and provenance record

Owner: P2 (Lee Mei Shuet). Scope: offline benchmark datasets only. This published record
holds no participant identifiers, per-recording scores or file inventories; the local
inventory written by `ml/scripts/data_inventory.py` stays under the git-ignored `ml/data/`.

| Field | Value |
|---|---|
| Record created | 12 Dec 2026 (Phase 00) |
| Branch / base | `feat/p2-ml-research` from `origin/main` `411c60821d54d3ffe7b725eccd7043d79fac869c` |
| Active task | `KIMORE_CTS_REGRESSION`: **selected, data access pending** |
| Fallback task | `UIPRMD_M07_BINARY`: **evaluated, data access pending** |
| Data downloaded | **None.** No archive, checksum or file structure has been verified locally. |

## 1. Primary: KIMORE (`KIMORE_CTS_REGRESSION`)

| Field | Status |
|---|---|
| Official reference | Capecci et al., IEEE TNSRE 27(7), 2019, doi:10.1109/TNSRE.2019.2923060 |
| Official distribution | Università Politecnica delle Marche VRAI project page `https://vrai.dii.univpm.it/node/204704`, which secondary search results say links to a university SharePoint folder |
| Reachability, 12 Dec 2026 | Project page **unreachable**: connection refused from the fetch tool and a 21 s connect timeout from `curl` on this machine. Open-access paper copy on core.ac.uk returned **HTTP 403**. |
| Terms of use / licence | **Not verified.** Search snippets describe the dataset as free and public; that is not licence evidence and has not been relied on. |
| Permission status | **PENDING**: terms not read from an official source |
| Archive version / checksum | Unknown, nothing downloaded |
| Files needed (to confirm against the real archive) | Exercise 1 Kinect v2 skeleton joint-position (and optionally orientation) files per recording, plus the clinical-assessment file holding cTS for Exercise 1. RGB and depth are **not** needed and will not be downloaded. |
| Not yet verified | Usable subject count (the 78 recruited is not assumed usable), folder layout, joint order, units, frame rate, score range and semantics, and whether the score join is one-to-one with skeleton recordings |

## 2. Fallback: UI-PRMD raw m07 (`UIPRMD_M07_BINARY`)

| Field | Status |
|---|---|
| Official reference | Vakanski et al., *Data* 3(1):2, 2018, doi:10.3390/data3010002 (read via PMC5773117) |
| Official distribution | University of Idaho page `https://webpages.uidaho.edu/ui-prmd/` |
| Reachability, 12 Dec 2026 | **Unavailable**: both `webpages.` and `www.webpages.` hosts return HTTP 301 to `https://www.uidaho.edu/404.htm` |
| Terms of use / licence | **Not verified.** Secondary sources name ODC PDDL v1.0 for the data. The paper's CC BY licence covers the article, not necessarily the data. |
| Permission status | **PENDING** |
| Facts read from the paper (Sec. 2–3) | 10 healthy subjects (s01–s10). m07 = standing shoulder abduction. Kinect: 22 joints, positions in mm, angles in degrees (YXZ Euler), 30 Hz. Vicon: 39 markers, 100 Hz. Full-length files are named `mXX_sYY_positions/angles`; segmented files add `_eZZ`; incorrect files sit in "Incorrect Movements" with the suffix `_inc`. Incorrect episodes were performed "arbitrarily in a suboptimal manner" by healthy subjects. |
| Constraints for this task | Use the raw (non-pre-aligned) m07 files with subject identity from the file names. Labels are correct vs suboptimal. Evaluation is subject-wise. Classification metrics only, never mixed with cTS regression. |

## 3. Decision

- `KIMORE_CTS_REGRESSION` stays the selected primary task. The switch to the fallback is
  **not** made, because KIMORE is blocked by host reachability rather than by a confirmed
  refusal or an unusable label linkage.
- Both official distributions are unavailable as of 12 Dec 2026, so per the P2 contract no
  data were obtained. Until access is established, later phases build only interfaces
  tested on **synthetic** inputs, labelled `is_synthetic: true`, with no official layouts
  invented.
- Unofficial mirrors (Kaggle, GitHub re-uploads, processed aggregates) were **not** used.
  Using one would need an explicit decision by P2, with the licence and provenance of that
  copy recorded here.
- MM-Fit is not a substitute. No new patient data will be collected.

## 4. Re-attempt procedure

1. Open the official page from a network that can reach it. Record the terms text and the
   date in this file and set the permission status.
2. Download only the skeleton and clinical-label (KIMORE) or raw m07 (UI-PRMD) archives into
   `ml/data/raw/kimore/` or `ml/data/raw/uiprmd/`.
3. Run `python scripts/data_inventory.py --dataset kimore` (or `uiprmd`) from `ml/`. It
   writes SHA-256 checksums and the file tree to `ml/data/inventory/` (ignored). Copy
   **only** the archive names, sizes and checksums into this record.
4. Confirm the linkage between labels and recordings before any modelling phase relies on it.

## 5. Limitations

KIMORE skeletons come from Kinect v2 and m07 from a lab setting with healthy subjects. Neither
transfers to webcam users of the application, and no model trained on them is connected to
user sessions (`Analysis.learned_result` stays null). Results are research benchmarks, not
clinical assessments.

## 6. Phase 01 status (12 Dec 2026): dataset engineering on fixtures only

No real data were available, so **no actual inventory, counts, exclusions or folds exist yet**.
Everything below was implemented and tested on synthetic, development-only inputs.

| Component | State |
|---|---|
| Research recording type | `ml/datasets/base.py`: time × channel float64, original length and units, pseudonymous subject key; separate from the webcam `PoseSequence` contract |
| UI-PRMD adapter | `ml/datasets/uiprmd.py`: segmented Kinect m07 positions, following the paper's naming, delimiter, 22 joints, mm and 30 Hz. **Unconfirmed against official files.** The three components per joint are named `c0..c2`, not assumed to be x/y/z. |
| KIMORE adapter | `ml/datasets/kimore.py`: `ACCESS_PENDING`, with no file parser. The layout-independent cTS join (`ml/datasets/targets.py`) is implemented and tested. The Exercise 1 source token (`Es1`) still needs confirming. |
| Inclusion policy | `inclusion-v1` (`ml/datasets/validation.py`). No imputation, and duplicates exclude every copy. `min_frames` is an engineering bound (`ml/configs/datasets_v1.json`). |
| Folds | `ml/common/splits.py`: 5 subject-grouped outer folds, seed `20261212`. Split IDs are `kimore_ex1_subject5fold_v1` and `uiprmd_m07_subject5fold_v1`. Manifests stay local; a split is frozen once written. |
| CLI | `ml/scripts/p2_dataset.py` with `validate`, `inventory`, `publish-summary`, `make-folds` and `check-folds` |

Actual command results on this machine (data root `ml/data`, empty):

- `validate --dataset kimore` exits **2** with `ACCESS_PENDING`.
- `validate --dataset uiprmd` exits **2** with `NOT_FOUND` (no files).

UI-PRMD fold feasibility: the paper reports 10 subjects, which gives 2 subjects per fold
across 5 folds. Each subject has both correct and suboptimal episodes, so every fold should
contain both classes. This is checked automatically by `make-folds` and has not been verified
on real files.

## 7. Phase 02 status (12 Dec 2026): baselines implemented, no real run

Transforms (`prep-v1`), features (`feat-v1`), baselines (`baseline-v1`), feature models
(`featmodel-v1`) and the fold runner (`runner-v1`) are implemented and tested on synthetic data.
**No real baseline run was executed:** KIMORE access is pending, no UI-PRMD files are present,
and the runner refuses real tasks while permission is pending (exit 5).

A synthetic smoke run (`training/run_baselines.py --task synthetic`, 12 synthetic subjects,
48 recordings, 5 subject folds) completed with 48/48 out-of-fold predictions for
`majority_class` and `logreg`. This is a software check only. No metrics were computed or
published.

## 8. Phase 03 status (12 Dec 2026): scratch CNN implemented, no real run

`cnn-v1` and the fold runner are implemented. **No real CNN run was executed:** the data are
unavailable, and both real tasks are refused while permission is pending (exit 5).

Synthetic smoke run (`training/run_cnn.py --task synthetic`, prespecified `cnn_v1.json`, CPU,
torch 2.15.0+cpu, 4 threads, about 20 s wall time):

- all 5 folds `COMPLETED` with 48/48 out-of-fold predictions;
- 13,937 parameters (12 synthetic channels);
- 2 validation subjects per fold;
- best epoch / epochs run: 32/47, 100/100, 41/56, 29/44, 5/20.

This only shows the pipeline executes end to end on random data. It says nothing about
performance, and no metrics were computed.

## 9. Phase 04 status (12 Dec 2026): evaluation and publication ready, no results

Matching, metrics, bootstrap, error analysis and fail-closed publication are implemented and
tested. `permissions.json` has no records, so publication refuses every run. No real run
exists, so no metric was computed or published. See `P2_BENCHMARK_REPORT.md`.

## 10. Phase 07 recheck (12 Dec 2026)

- KIMORE: `https://vrai.dii.univpm.it/node/204704` timed out again (20 s, no response).
- UI-PRMD: `https://webpages.uidaho.edu/ui-prmd/` redirects to `https://www.uidaho.edu/404.htm`,
  which now returns HTTP 403.
- Nothing was downloaded. `permissions.json` still has no records and `published_runs.json`
  still lists no runs. Re-attempt using §4 once a host or the authors provide access.

## 11. Current v0.2 decision · 12 December 2026

This supersedes the v1 access assumptions above. No download date, archive version,
checksum, usable count, recordings, exclusions or real splits are available.

* [KIMORE project](https://vrai.dii.univpm.it/node/204704) timed out after 15 seconds
  in curl. The [university abstract](https://iris.univpm.it/handle/11566/267561)
  describes a free dataset but supplies no verified terms or recording join here.
* The former Idaho URL redirected to /404.htm (403). The [authors' distribution](https://www.idahofallshighered.org/vakanski/ui-prmd.html)
  explicitly identifies [PDDL 1.0](https://opendatacommons.org/licenses/pddl/1-0/).
  It describes m07 shoulder abduction, positions in mm and segmented episodes.
  Both Segmented Movements and Incorrect Segmented Movements links redirected
  to OneDrive and returned HTTP 403, including direct download attempts.
  No archive acquired. Paper naming, joint order, rate, delimiter, suffixes,
  episode counts and coordinate convention still require file inspection.
* Preserve KIMORE first. Escalate access to the team for authorised source files.
  Neither host error proves permanent refusal. If KIMORE fails permission,
  linkage or grouping, use verified raw m07 only. A3 also needs m07 independently.
  No mirrors, RGB, depth, patient collection or aggregate release.
* Proposal §6.1 reports two processed Vicon arrays of 63 × 229 × 117 finite
  aligned/scaled angles. No files found in the project data locations to repeat
  this check. Exclude them from scoring. See data_inventory.csv.
* git check-ignore confirmed both ml/data/raw roots. Store local checksums,
  identity mapping, original timings and split membership privately.
  Keep publication registry empty pending separate review.
