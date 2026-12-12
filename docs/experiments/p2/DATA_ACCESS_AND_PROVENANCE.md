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
