# Requirements package (local reference)

The development requirements package is stored at the repository root in
`_requirements/`. It is **git-ignored by default** and is a temporary local reference:
no application code, test, CI job, asset or migration depends on it (guarded by
`tests/contracts/test_requirements_isolation.py` and an ESLint rule). Deleting the
folder does not break the application.

## How to obtain it

1. Get `RehaVerse_Fusion_Requirements_Package.zip` from the team's shared channel
   (WhatsApp group / shared drive maintained by P1).
2. Extract the contents of its `RehaVerse_Requirements/` folder into `_requirements/`.
3. Optionally copy the lecturer's instruction and the submitted proposal into
   `_requirements/source/`.
4. Verify the checksums below.

Tracking `_requirements/` in Git requires an explicit team decision recorded in
`docs/decisions/`, confirming that every file may be shared in the repository.

## Package actually received (audited 12 Dec 2026)

Zip SHA-256: `36cbcab16ba61ee232e17a49ca957a5bc6c8257df0e4c5df6df6d198661db5c8`

The package declares itself **Version 0.1** (12 Dec 2026). It contains 8 files and no
`PACKAGE_MANIFEST.json`, so no publisher-provided hashes were available to verify
against; the hashes below were computed locally on receipt.

| File | SHA-256 |
|---|---|
| `00_SHARED_PROJECT_SPEC.md` | `dfea2f1834f79d8ecdeec57cd3ea0b0f238a4a9f2ed6bfc80891ae60ba6baf65` |
| `01_SHARED_INTERFACE_CONTRACT.md` | `f28120cf5b8cb0adeef236803a17bc34a4a9ae6e82a249a717b150c3eaac8ec7` |
| `AGENTS.md` | `649867c5867845b4be7cf33b1aa05553c21f7749e2e61cbf15656befdad82bb5` |
| `P1_WONG_JIA_HUI_REQUIREMENTS.md` | `d9f4403cb43f775141595450039e0a0d18f466ffe7edba86e21e9f9f67431dbb` |
| `P2_LEE_MEI_SHUET_REQUIREMENTS.md` | `6110f5a295d1fef29f96155fc597878ebc5a4f050767a6b4a8681356ce493e34` |
| `P3_CHRIST_TING_SHIN_LING_REQUIREMENTS.md` | `111b042035cb5fa9bec4ac069bc45446721587783da60e0969fbf42ce727dc68` |
| `P4_LOH_SU_TING_REQUIREMENTS.md` | `6ed1159bb6051845f74c012f621603416c3e8097991a2f4b6b71e10617120a42` |
| `README.md` | `bb167d3f075189f32c05867e24c8d71a7e715e5dccd96cb3287f7b5d76746c63` |
| `source/SCSE3103 Cognitive Computing Proposal - NextLevel.pdf` | `17a5d09a355b2c90900a5acb312d517886ae50f9928acdcbade93590a62844d2` |
| `source/SCSE3103_Cognitive_Computing_Project_Instruction_ver1.0.docx` | `3c740db1ab6c605b1b33e16def59564644cd7afcba0559d6bbc0f1800d6b8d6d` |

### Discrepancy with the Phase 0 brief

The Phase 0 brief refers to *Requirements Package v0.2* containing additional files
(`02_REQUIREMENTS_AUDIT_ZH.md`, `03_IMPLEMENTATION_DEFAULTS.md`,
`04_PROJECT_EXPLAINED_ZH.md`, `PACKAGE_MANIFEST.json`, `examples/`, `templates/`).
**These were not in the package received.** Where the brief cited them (e.g. feature
and pause JSON consistency against `03_IMPLEMENTATION_DEFAULTS.md`), the items were
recorded as open decisions instead of being resolved. P1 should obtain v0.2 and
re-run this audit.

## Authority order

1. Lecturer's project instruction · 2. Submitted proposal · 3. Requirements package ·
4. Supplementary brainstorming · 5. Engineering recommendations. Lecturer-approved
changes supersede earlier requirements when documented.
