# P4 report input and demonstration plan

12 December 2026. Draft based on real local work; this is not final report PDF,
slide deck, rehearsal recording or a released system. P2 integrates the group report;
P1 coordinates approved release. Proposed slots follow the lecturer's recommended
10-minute presentation/demo plus 5-minute Q&A; all four members speak.

## Report contribution ready for integration

Use `P4_DESIGN_CONTRIBUTION.md` for the DTW recurrence, degree-distance rationale,
bounded complexity, original-time pause definition, shared dependencies and review
sequence/data-flow diagrams. Implementation paths and tested commits are in the
cumulative log. No existing application shell, auth or database foundation was
replaced. All new data contracts are internal until affected-owner approval.

Observed synthetic Appendix B result (`evidence/P4_APPENDIX_B.json`): reference
duration 2,000 ms, paused attempt 3,500 ms, actual DTW cost 0, pause 1,500 ms,
signed error 0 against the fixed prior synthetic annotation. This demonstrates
that phase alignment can hide timing differences; it does not establish medical
accuracy or actual-camera pause error. Existing source fixtures and their hashes
are unchanged. Annotation comes from proposal Appendix B, not held-out human labels.

Failure analysis: equal timestamps are rejected by P4 internal velocity inputs;
missing observations withhold pause result; sparse IDs are mapped explicitly;
large arrays are bounded before DTW allocation; slow smooth movement at the current
velocity threshold can be flagged as a hold. Tests deliberately retain that known
ambiguity. Actual viewpoint/occlusion/fairness testing requires permitted capture
data; no demographic or clinical inference is made.

Review outputs are separate immutable human events; internal tests check denial,
revision/idempotency planning and preservation of original statements. Real actor,
assignment, SQL transaction, restart and deletion evidence is absent. Do not claim
A7 or successful live review on the basis of injected callbacks or planned records.
Known limitations and future work are the concrete blockers in the QA handoff.

Attribution for group references: submitted proposal ref [2] Sakoe/Chiba DTW,
ref [3] rehabilitation movement assessment review and ref [5] MediaPipe if/when the
P3 adapter is used. Copy full bibliographic entries from the actual proposal and
verify before submission; no new literature verification or third-party avatar
asset is claimed here. AI-use and contribution records accompany the local work;
Loh Su Ting must personally verify/understand and confirm course policy before
assessed use. No signature or lecturer permission is fabricated.

## Presentation and demo script (pending integrated team implementation)

| Time | Speaker | Content | Current readiness |
|---|---|---|---|
| 0:00–2:00 | P1 Wong Jia Hui | Adult trainee/supervisor problem, approved reference, architecture, start capture | Foundation exists; full capture/session flow pending |
| 2:00–4:00 | P3 Christ Ting Shin Ling | Tracking quality, measured cues, fired fuzzy rules and rejected input | Owner integration/evidence pending |
| 4:00–6:30 | P4 Loh Su Ting | Original vs DTW phase; explain why 1.5s pause survives original timing; supervisor note/correction | Independent synthetic algorithms/components testable; live saved-session/review pending |
| 6:30–8:30 | P2 Lee Mei Shuet | Actual offline baseline/Ridge/CNN comparison, subject splits and uncertainty | Results not supplied; do not fill with demo metrics |
| 8:30–10:00 | P4 + team | Failure case, privacy, human oversight and actual limitations | Explain current blockers truthfully; no clinical claims |

Current reproducible P4 demonstration is **synthetic tests/CLI**, not a live webcam
session: backend `python -m app.replay.angle_experiment`; frontend targeted
`npm test -- tests/p4-renderer.test.tsx tests/p4-playback.test.tsx tests/p4-phase.test.tsx`.
Review tests use injected synthetic props and no sign-in bypass. Ordinary app routes
retain their no-session/sign-in-required states. Do not switch to silent synthetic
fallback when a real request fails. No public demo link or screenshot is fabricated.

## Rehearsal checklist (not yet performed)

- [ ] Reviewed release/tag, setup/dependency file and exact run commands recorded.
- [ ] Each speaker has verified their actual functionality/results and whole-system Q&A.
- [ ] Approved normal input with reference revision and actual both-mode replay/save/review.
- [ ] Approved edge input: unable-to-assess, missing alignment or denied review, clear reason.
- [ ] Real auth accounts/assignments, temporary demo DB and reset plan approved by P1.
- [ ] Local assets/core operate without Watch/model/GPU; projector/viewport/keyboard tested.
- [ ] No raw personal data, private identity, secret or unapproved video in screenshots.
- [ ] Time the actual 10-minute sequence and 5-minute Q&A; log actual rehearsal findings.
- [ ] Backup recording only from permitted inputs and successful real run; it does not
      replace live demonstration without lecturer approval.

Q&A preparation: DTW is alignment, not ML; original time is independent of phase;
review priority is not safety/recovery; public ML benchmarks are separate from live
assessment; participant-wise splits prevent leakage; unavailable is not zero; real
auth is not a UI role selector; 3D and Watch do not block the core.

## Submission handoff (all unverified until produced)

P1/P2 confirm actual GroupXX and naming `SCSE3103_GroupXX_RehaVerseFusion_Deliverable.ext`,
final report PDF (recommended 12–18 pages excluding references/appendices), slides
PDF/PPTX, repository URL and immutable tested tag, setup/dependencies, permitted
sample inputs, test/evaluation evidence and AI-use statement in each assessed
document. The current local feature branch is not the immutable release/tag.
15 Jan freeze is the team's plan; final report/prototype/demo deadline is
21 Jan 2027, subject only to actual lecturer updates. No submission, external
message, backup video, slide export or release is performed automatically here.
