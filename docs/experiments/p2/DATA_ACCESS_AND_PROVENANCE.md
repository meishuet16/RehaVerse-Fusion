# Data access and provenance · P2 v0.2

**Phase C update, 18 December 2026.** [Raw m07 fallback and reproduction](PHASE_C.md)
supersedes earlier modelling restrictions for the pinned A5 snapshot only. Local training
used m07-pddl-raw-v1 under the documented PDDL basis. KIMORE and publication remain blocked.
The B3 mm metadata changed to source units. Use the Phase C fingerprint for new splits.

## Phase B3 · 18 December 2026 · supersedes earlier access decisions

Rechecked the public [Drive root](https://drive.google.com/drive/folders/1b1anGzSytePiCUyoz8AlGMV2G54e_ZeC).
It lists CG and GPP, with no root licence file visible. Reused the B2 Exercise 1 snapshot.
All 241 Drive metadata entries matched local sizes and MD5s, including the identical workbook collision.
The 240-file manifest SHA-256 below reproduced. [Capecci et al.](https://pubmed.ncbi.nlm.nih.gov/31217121/)
describe a free research dataset with clinical scores per exercise. This and the submitted
academic project support local research analysis. No explicit blanket redistribution licence
was found. No author or lecturer sign-off condition was identified in the source.
Keep individual data private. Linkage and measurement interpretation still block A5.

Rechecked both B2 movement ZIP SHA-256, MD5 and CRC checks and README MD5 against the
[Zenodo release](https://zenodo.org/records/23104965). Also inspected UI-PRMD Visualize.zip
(255330 bytes, MD5 384ce6d58afabfc39524f76ab9419eef, CRC passed, SHA-256
`df21d5260c155f88bb889068e6bccd45b61f42ed21daefc3fba5836a9d1656d9`).
Read Animation.m without executing it. Bundled examples were excluded. See [B3 handoff](HANDOFF.md).

## Historical acquisition notes

**Current status** · Both sources acquired in B2. See the final two entries for checksums and remaining restrictions. Earlier access results below are historical.

12 December 2026 · Lee Mei Shuet · `feat/p2-v02-research-completion` · [Issue #1](https://github.com/meishuet16/RehaVerse-Fusion/issues/1)

**A5 BLOCKED.** No official archives were acquired, no real subjects were counted and no real-data training was run. The local training-readiness record has not been created because archive, version, fingerprint and schema checks remain incomplete. No aggregate results have been approved for publication under the separate project release gate. This record replaces the previous access notes. See [data inventory](data_inventory.csv) and [data sheet](DATA_SHEET.md).

## Primary · KIMORE_CTS_REGRESSION

[Capecci et al., IEEE TNSRE 27, 2019](https://doi.org/10.1109/TNSRE.2019.2923060) describe the Kinect dataset. The [university abstract](https://iris.univpm.it/handle/11566/267561) describes free availability. The [project page](https://vrai.dii.univpm.it/node/204704) timed out after 15 seconds in curl. This is an access limitation. Terms remain unverified.

Exercise 1 is the two-handed bar lift. Acquire only skeletons and the recording-level clinical total score (cTS) source. Do not request RGB or depth. The study recruited 78 people. Eligible counts remain unknown. Verify version, timing, units, joint order, exercise token, score column, granularity, subject grouping and one-to-one linkage before implementing a reader. `ml/datasets/kimore.py` reports ACCESS_PENDING. The generic join in `targets.py` cannot establish those facts.

## Fallback and independent rule study · raw UI-PRMD m07

[Vakanski et al., Data 3(1), 2018](https://doi.org/10.3390/data3010002) describe standing shoulder abduction. The old Idaho URL redirected to a 404 page returning HTTP 403. The [authors’ current distribution page](https://www.idahofallshighered.org/vakanski/ui-prmd.html) was reachable and explicitly identifies [Open Data Commons PDDL 1.0](https://opendatacommons.org/licenses/pddl/1-0/) for the dataset. **Dataset licence verified at source.** The article licence is separate.

Both author links, Segmented Movements and Incorrect Segmented Movements, redirected to OneDrive and returned HTTP 403, including direct download attempts. No archive was obtained. This failure does not revoke the stated licence. No unofficial copy was used.

The authors describe ten healthy participants, segmented episodes and millimetre positions. The paper reports 22 Kinect joints and 30 Hz. Raw delimiter, axis order, joint mapping, timestamps, counts and correct/suboptimal labels still need confirmation against files. The provisional c0/c1/c2 parser is exercised only on marked SYNTHETIC inputs. The label does not identify the cause or severity of a deviation.

## Decision and outstanding evidence

Retain KIMORE first. If terms, cTS linkage or grouping make it unusable, record that evidence before switching to verified raw m07 for UIPRMD_M07_BINARY. Temporary host failure alone does not select the fallback. P3 needs raw m07 independently for UIPRMD_M07_RULE_COMPARISON. Escalate both archive access problems to the team. Do not combine task labels.

Proposal §6.1 reports two processed m07 Vicon arrays of 63 × 229 × 117 finite angle values, already aligned and scaled. No permitted local copies were available for an independent recheck. Exclude these from scoring. MM-Fit is optional methodological context and MOMENT remains deferred.

## Controlled acquisition and release

Follow [REPRODUCTION.md](REPRODUCTION.md) after access. Record the source, actual download date, version and SHA-256 in the local inventory. Those fields, missing files, exclusions, eligible counts and real split hashes remain unknown. Git ignores both `ml/data/raw/kimore/` and `ml/data/raw/uiprmd/`. Keep identity maps separate and restricted. Never publish individual cTS, identifiers, checkpoints or predictions.

**Internal training-readiness gate (separate from the dataset licence).** [REPRODUCTION.md](REPRODUCTION.md) requires a local `ml/data/training_permissions.json` record before a real-data training command can run. That record binds a run to a documented source/use basis and a verified archive, dataset version, fingerprint and schema. It is an internal project control, not an additional licence condition imposed by UI-PRMD's PDDL 1.0. For UI-PRMD, the authors' PDDL statement is the source-level basis for reuse of the rights it covers. The local record remains absent because no archive, version, fingerprint or actual schema has been verified; this is a data-readiness blocker, not evidence that the authors withheld a separate training grant.

Separately, [permissions.json](permissions.json) is the project's aggregate-publication review registry, while [published_runs.json](published_runs.json) is the publication allowlist. Both remain empty. This means no real aggregate benchmark result is approved for publication or serving under the project workflow; it does not negate the source-level PDDL 1.0 dedication. See [GATES.md](GATES.md) for human data controls.

## Phase B recheck · 17 December 2026 (Malaysia)

**Neither source is ready for Phase C.** The results below are observations from
this environment. They do not establish permanent withdrawal or a requirement to sign in.
The 12 December entries above remain historical.

| Source checked | Result | Evidence boundary |
|---|---|---|
| [KIMORE project](https://vrai.dii.univpm.it/node/204704) | HTTP and HTTPS both timed out after 20 seconds without a response. The [alternate university path](https://vrai.dii.univpm.it/content/kimore-dataset) also timed out after 15 seconds. | No distribution terms, skeleton-only link or score package verified. |
| [University record](https://iris.univpm.it/handle/11566/267561) and [paper](https://doi.org/10.1109/TNSRE.2019.2923060) | University abstract readable via web retrieval. Local GET returned 403 for the record and 202 at IEEE after DOI redirect. | The abstract describes free availability and skeleton capture. It does not establish permission for this release or a recording-level cTS join. |
| [UI-PRMD authors](https://www.idahofallshighered.org/vakanski/ui-prmd.html) and [PDDL 1.0](https://opendatacommons.org/licenses/pddl/1-0/) | Both returned 200. Authors expressly apply PDDL 1.0 to the dataset. The [paper](https://doi.org/10.3390/data3010002) is a separate source. Local DOI redirect returned 403 at MDPI. | PDDL 1.0 is a public-domain dedication for the copyright and database rights it covers; it is not limited to academic use. It does not cover unrelated rights such as patents or trademarks, or replace applicable privacy, institutional or course requirements. |
| [Segmented Movements](https://1drv.ms/u/c/2600ce6ff81ee427/IQC9eKnEtNuXSa7xBkqyQ4F8Af7UWPXERZQuiBzuXYKbkLs?e=5L0syk) · listed 197 MB | Author link redirected with 301 to OneDrive, then 403 Forbidden on both GET attempts. | No archive received. |
| [Incorrect Segmented Movements](https://1drv.ms/u/c/2600ce6ff81ee427/IQDrDiTy9kFQSpNint0GXr8AAe0ehfx9slOVh4kG6PPuWHE?e=gN0pP4) · listed 203 MB | Same 301 then 403 on both GET attempts. Both links also produced curl exit 56 after the 403 during TLS shutdown. | No archive received. |

No archive name, acquisition date, version, SHA-256, integrity result, file fingerprint,
eligible count or exclusion count is available for either dataset. No permitted processed
Vicon copy was located in the configured workspace. No credentials, terms acceptance,
unofficial mirrors, video downloads or new permission records were used.

### Decision and escalation for issue #1

1. Keep KIMORE primary. Ask the authors for a working official skeleton and score
   distribution without RGB or depth, applicable research terms, a release dictionary
   and the Exercise 1 recording-to-cTS key including repeat handling and scale.
2. Request refreshed author links for both segmented UI-PRMD archives and confirmation
   of component order, timebase and stable participant keys across conditions. P3 needs
   raw positions independently of the A5 fallback. See [schema checks](DATA_SHEET.md).
3. Lee Mei Shuet should raise both access failures with Dr Sim Hiew Moi and the team.
   Seek an authorised access route and document any decision before changing scope.
   A timeout alone leaves KIMORE eligibility unresolved. A5 and the raw A3 comparison
   remain blocked. No external contact or lecturer approval is implied.

On receipt, preserve originals under the ignored local data root, log source, release,
date and SHA-256, compare any publisher checksum and test integrity before extraction.
Reject absolute paths, traversal, links and conflicting destinations. Extract into an
isolated directory. Reconcile expected files and keep detailed inventories restricted.
Verify the archive, schema, source-level terms and any applicable institutional or course requirements before enabling real input. Then complete the internal training-readiness record. Aggregate publication remains a separate project review.

## B2 · KIMORE snapshot · 17 December 2026

This supersedes the access outcome above. The [IEEE publication](https://ieeexplore.ieee.org/abstract/document/8736767/authors)
links the [KiMoRe Drive](https://drive.google.com/drive/folders/1b1anGzSytePiCUyoz8AlGMV2G54e_ZeC?usp=share_link)
for depth and skeletons and describes a freely available movement benchmark.
This supports the provenance of the research copy. No explicit licence covering clinical
spreadsheets or derived publication was verified. Confirm the permitted use with the authors
and lecturer before training. Do not redistribute individual data.

Enumerated CG and GPP across all five group directories. Selected Es1 only, including
JointPosition and matching TimeStamp CSVs under Raw and ClinicalAssessment XLSX under Label.
Drive listed 241 downloadable objects. One same-path workbook collision caused an exclusive
write refusal. Both Drive objects have the same MD5 and size. All 241 metadata entries
match the 240 preserved local files (46,658,011 bytes). No video or depth files were fetched.
Two MATLAB source files from one Es1 Script directory were read separately as layout
documentation only, without execution. No archive or release number was supplied.

Local file SHA-256 values and relative paths remain private. SHA-256 of the UTF-8 JSON
mapping of POSIX paths relative to raw/kimore to lowercase SHA-256 strings, Python
json.dumps with sort_keys=True and default separators, excluding the scripts, was
`10b015ba867b2655c223ada1dbf61ceb920cad951186b88c1572e9c4f047dcf5`.
This identifies a source snapshot only. No accepted dataset fingerprint or training record.
See [data sheet](DATA_SHEET.md) for the blocking linkage and timing findings.

## B2 · UI-PRMD · acquired 17 December 2026

[Zenodo record 23104965](https://zenodo.org/records/23104965) version 1.0 lists
11 January 2018 as publication date. The deposit was created 2 October 2026.
The record owner's profile lists Aleksandar Vakanski, University of Idaho. The creators
are Vakanski, Jun, Paul and Baker. The metadata and README link the [original paper](https://doi.org/10.3390/data3010002)
and [author distribution](https://www.idahofallshighered.org/vakanski/ui-prmd.html).
The record export, README and author site agree on [PDDL 1.0](https://opendatacommons.org/licenses/pddl/1-0/).
This supports redistribution and reuse for the covered rights. Privacy, internal readiness
and aggregate release controls remain separate. No byte comparison with OneDrive was possible.

Downloaded via Zenodo HTTPS, resuming an interrupted transfer using byte ranges.
Verified all published MD5s and both ZIP CRCs before accepting the subset.

| File | Bytes | Zenodo MD5 | Local SHA-256 |
|---|---:|---|---|
| README.md | 8014 | e0e598d5f0a9e1276705ca63e944c349 | d411dddc51dec53071934d2b164e5fcebff8b54eacd6c0eb55ef31441ee27868 |
| Segmented Movements.zip | 206962745 | 7626dfdd0ceb3a7cebf9e1e0d0cb173f | 37478419e5bd6cdb814a94d1ec0fa0b2dfa6497cae03d25e1c2fbc51c676d721 |
| Incorrect Segmented Movements.zip | 213516724 | edce6554a6a295729a23f8209f50dea4 | d886f76e5096e934f7200a9307a2ad29327ab396a3728439f8e9bcd4717ac154 |

Only the segmented Kinect m07 positions were extracted. No Reduced Data download.
The [raw audit](REPRODUCTION.md) establishes coverage and file structure. See the
[P3 handoff](HANDOFF.md) for remaining geometry work. Neither task has a training
record, approved aggregate publication, frozen split or real model result.
