# Data access and provenance · P2 v0.2

12 December 2026 · Lee Mei Shuet · `feat/p2-v02-research-completion` · [Issue #1](https://github.com/meishuet16/RehaVerse-Fusion/issues/1)

**A5 BLOCKED.** No official files were acquired, no real subjects were counted and no training or publication grant was recorded. This record replaces the previous access notes. See [data inventory](data_inventory.csv) and [data sheet](DATA_SHEET.md).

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

Local training approval requires matching version, fingerprint and verified schema in the private training registry. Separately, [permissions.json](permissions.json) contains no aggregate release grants and [published_runs.json](published_runs.json) lists no runs. A published licence alone does not populate either registry. See [GATES.md](GATES.md) for human data controls.

## Phase B recheck · 17 December 2026 (Malaysia)

**Neither source is ready for Phase C.** The results below are observations from
this environment. They do not establish permanent withdrawal or a requirement to sign in.
The 12 December entries above remain historical.

| Source checked | Result | Evidence boundary |
|---|---|---|
| [KIMORE project](https://vrai.dii.univpm.it/node/204704) | HTTP and HTTPS both timed out after 20 seconds without a response. The [alternate university path](https://vrai.dii.univpm.it/content/kimore-dataset) also timed out after 15 seconds. | No distribution terms, skeleton-only link or score package verified. |
| [University record](https://iris.univpm.it/handle/11566/267561) and [paper](https://doi.org/10.1109/TNSRE.2019.2923060) | University abstract readable via web retrieval. Local GET returned 403 for the record and 202 at IEEE after DOI redirect. | The abstract describes free availability and skeleton capture. It does not establish permission for this release or a recording-level cTS join. |
| [UI-PRMD authors](https://www.idahofallshighered.org/vakanski/ui-prmd.html) and [PDDL 1.0](https://opendatacommons.org/licenses/pddl/1-0/) | Both returned 200. Authors expressly apply PDDL 1.0 to the dataset. The [paper](https://doi.org/10.3390/data3010002) is a separate source. Local DOI redirect returned 403 at MDPI. | The dataset dedication permits academic reuse. Privacy obligations and project release review still apply. |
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
Verify the schema and permissions before enabling real input. Follow the separate training
and aggregate publication checks above.
