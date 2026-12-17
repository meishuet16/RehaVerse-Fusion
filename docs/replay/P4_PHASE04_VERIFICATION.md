# P4 Phase 04 — landmark adapter and C0 handoff

12 December 2026. P4-F01–F03 / O4/A2/A4. Independent angle-candidate boundary and
handoff ready for review. **C0 and production landmark integration are blocked.**
Lecturer instruction/submitted Proposal precede requirements v0.2 and this roadmap.

## Repository audit and authority

Branch `feat/p4-motionmirror-qa`; clean starting commit `9be7a20`, previously verified
main base `411c60821d54d3ffe7b725eccd7043d79fac869c`. Implementation/tests: `f1a8895`.
The following docs commit records this handoff; final Git log provides its SHA.
Existing Phases 05–07/09/10 work preserved; no reinitialisation or direct main work.

Actual P3 backend has only `__init__.py` and README; no canonical geometry/quality/
feature implementation. Frontend perception is idle CameraStage, with no landmark
capture. Common fixtures are still only public synthetic angle arrays; no approved
MediaPipe joint map, camera axes/units/projection, bilateral geometry or reference
excursion producer exists. Draft contract proposes WORLD_M; this is not a verified
coordinate implementation. Mirroring must remain display-only; anatomical LEFT/RIGHT
must come from P3, not camera flip or P4 inference.

Open decision log still marks D-01–D-05 OPEN, D-07 PROPOSED; no affected-owner
approvers/dates. P1 reference revision/authorisation and actual replay orchestration
also absent. No gate, geometry, auth or approved producer interface was invented.
Verified v0.2 stays ignored in `_requirements`; never imported at runtime/tests.

Changed: new P4 `backend/app/replay/candidate_adapter.py`, local
`backend/tests/replay/test_phase04_candidate.py`, P4 replay README, executed example
and documentation/logs. No P3/P1 source, shared models/generated schema/TypeScript,
shared fixtures/generator, routes, migrations or frontend changed.

## Exact callable — internal candidate only

```python
from app.replay.candidate_adapter import (
    CandidateAngleInput, CandidateReference, CandidateReplay, evaluate_angle_candidate,
)

# binding and both angle inputs must be assembled from real server/P3 facts by
# a future approved adapter. They are NOT raw client JSON or PoseSequence objects.
result = evaluate_angle_candidate(binding, reference_input, attempt_input)
```

Signature:
`evaluate_angle_candidate(binding: CandidateReference | None, reference: CandidateAngleInput | None, attempt: CandidateAngleInput | None, *, pause_config=DEFAULT_PAUSE_CONFIG, alignment_config=DEFAULT_DTW_CONFIG) -> CandidateReplay`.

Private version `p4-internal-angle-candidate-v1`; every result explicitly carries
`contract_status=INTERNAL_NOT_C0_APPROVED`. This is not a shared API, Pydantic DTO,
landmark parser, production service or evidence of real approval. No route registered.

- Binding: actual reference ID/revision/approval and P3 ReferenceExcursions. Approval
  and quality fields are external facts, not calculated/authenticated here. P1 must
  resolve authorisation/approved immutable revision before calling an approved adapter.
- Input: existing immutable AngleTrack; external quality/config and pipeline versions;
  explicit mask basis/policy; reference ID/revision; mask original IDs and booleans.
  Initial candidate requires bilateral LEFT,RIGHT ordering. Earlier pure algorithms'
  unilateral support remains unchanged; P3 bilateral production scope not confirmed.
- Validate both gate facts before mathematics; reject missing/rejected/unknown gate,
  wrong revision/ID, absent angles/reference feature, incompatible exercise, side,
  feature/profile or producer versions. Both inputs must share pipeline/mask/quality
  versions. Missing/invalid excursions withheld, never inferred by P4 geometry.
- Mask must be immutable, explicit RECEIVED_POSITION, same length and exact original
  ID order as received samples. Sparse frame IDs are labels, never offsets. Do not
  infer expected slots from ID gaps or assume 30 Hz. Received mask is a **private
  convention** awaiting D-03, not a conversion of the current draft valid_mask.
- Existing strict AngleTrack construction validates raw samples; malformed raw JSON
  parsing belongs to the future approved producer adapter. Structural readiness
  requires two observed samples, not a new 80% tracking gate. Source cap reused from
  DtwConfig. Refused boundary cases do not call DTW or pause (verified with fail spies).
- Reuse mask_received_samples, measure_track_holds and align_tracks; no second pause,
  spatial extractor or quality algorithm. Originals remain immutable. Missing angles
  remain missing, not zero. Explicit continuity facts preserve unobserved intervals.
- Fatal input returns UNAVAILABLE, null duration and null alignment with reasons.
  Valid no-pause is distinct from unavailable. Default DTW rejects missing/discontinuous
  input. Existing explicit exclude experiment may return a real partial path plus
  original excluded/gap IDs, but candidate is PARTIAL, never complete. Pause aggregate
  remains null for broken attempt observations; partial intervals are diagnostic only.
- Result attaches original binding, validated producer versions, actual algorithm and
  frozen config snapshots. Internal AVAILABLE means these angle computations succeeded,
  **not** C0/real-landmark/A1/A4 acceptance or clinical validity.

## Executed input/output, not an invented runtime response

`evidence/P4_PHASE04_CANDIDATE_EXAMPLE.json` was written by executing the test, with
complete typed input dataclass serialisations and actual output/rejection. It includes
LF-normalised source/fixture hashes. All gate/approval/profile/producer facts in this
example are **synthetic boundary test doubles**, explicitly not P3-produced results.
Reference excursions 81/81 degrees are declared synthetic input, not a P4 extractor.
Equal LEFT/RIGHT channels are labelled replication, not measured bilateral motion.

Actual angle inputs: public 61-sample / 2,000 ms reference and 106-sample / 3,500 ms
paused attempt. Test-only sparse IDs: reference `100+3*i`, attempt `1000+7*i`.
Output: 106 real computed pairs, endpoints `(100,1000)` → `(280,1735)`; pair 61 is
`(145,1420)`, corresponding to original 500/2,000 ms. Reference ID 145 maps to 46
attempt frames. Raw/mean DTW costs 0 degrees; original pause 1,500 ms, endpoints
attempt IDs 1105→1420 at 500→2,000 ms. Gate rejection example contains null
duration/path, not zero. No handwritten successful shared Analysis payload.

Reproduce from `backend/` (output environment variable is optional; no artifact is
written during ordinary tests):

```powershell
$env:P4_PHASE04_EXAMPLE = '../docs/replay/evidence/P4_PHASE04_CANDIDATE_EXAMPLE.json'
.venv/Scripts/python -m pytest tests/replay/test_phase04_candidate.py -q
Remove-Item Env:\P4_PHASE04_EXAMPLE
```

Actual task execution restored any prior environment value. Initial annotation
constants were imported before algorithm calls from the existing independent
synthetic annotation module. No camera ground truth or new human annotation claimed.

## C0 proposal and shared-schema gaps — all unapproved

| Decision | Actual gap / proposed owner handoff | Status |
| --- | --- | --- |
| D-01 | P3 per-side trajectories, original capture origin, reference excursion and exercise/profile/config metadata; P1 immutable reference binding | OPEN |
| D-02 | PauseResult needs candidate intervals with start/end original IDs, ms endpoints/duration, longest selection, unavailable/partial diagnostic semantics and config provenance | OPEN; current shared result has scalar endpoints only |
| D-03 | Confirm received positions vs sparse IDs vs expected slots, exact mask association, continuity/cadence policy/denominator; no guessed slot insertion | OPEN; current draft wording not adopted |
| D-04 | Explicit absolute versus reference-relative lean and per-side excursion fields must come from P3 | OPEN; no P4 lean extraction |
| D-05 | P3 publishes canonical anatomy IDs, axes/units/mirror policy and known-geometry generator; P4 contributes pause/gap variants with P1 review | OPEN; full landmark fixtures absent |
| D-07 | P1 coordinates models → export → TS → contract tests, plus Analysis.status and structured source_refs | PROPOSED, not frozen |

Actual shared models still lack Analysis.status, per-side excursion fields and
interval arrays; FeedbackStatement.source_refs is list[str], not structured refs.
No shared change made. Candidate frame_pairs already contains original IDs; future
approved conversion to AlignmentResult `{ref_index, attempt_index}` must resolve
those IDs to actual frames, not filtered positions, preserve exclusions/gaps and
validate stored reference/config versions. Never export an invented path on failure.

Landmark fixture backlog for **both** exercises: normal, paused, reduced-range,
trunk lean, missing, occluded, exact 80% boundary. P3 must provide geometry/expected
angles; P1 reviews generator/manifest edits. No fake landmark generator added.
Existing Phase 05 drawing sketches remain separate renderer evidence. Tests reject
external UNASSESSABLE facts for 45/61 and 4/5 masks: 45/61 is below 80%; 4/5 meets
ratio alone, not all other gate criteria. P4 does not calculate a competing gate.

## P1/P3 integration handoff prepared locally

Required real order: authorised session/reference revision → both P3 quality checks
→ P3 spatial features and P4 original-time pause → fuzzy only when required features
available → P4 DTW → immutable analysis/persistence. Do not use candidate availability
as a substitute for auth/gate or invent missing fuzzy inputs. Missing optional Watch/
ML does not stop camera rules; no optional subsystem added here.

P3 must supply canonical extracted trajectories and fixtures; P1 must supply stored
approved reference and context and coordinate the agreed adapter/schema. A future
public adapter should translate stable internal failures to the approved shared
unavailable/error contract. No messages sent, approval or review meeting fabricated.

## Checks and stop point

35 new Phase 04 cases; **88 targeted passed**, running Phase 01–04 test files together.
Actual targeted command from backend:
`.venv/Scripts/python -m pytest tests/replay/test_phase04_candidate.py tests/replay/test_phase01_inputs.py tests/replay/test_phase02_dtw.py tests/replay/test_phase03_pause.py -q`.
Coverage: both exercise metadata, bilateral ordering, exact version/revision binding,
missing reference/feature, rejected/unknown gates, wrong masks/IDs/length/type/basis,
unobserved/insufficient samples, source cap, discontinuity, strict vs explicit exclude,
immutability, original IDs/time/configs, typed example serialisation and null rejection.
No test failure or lint issue after formatting; no test policy/config weakened.

Full first Ruff native exit independently enforced, then `scripts/test-all.ps1`:
**223 backend, 104 frontend, 9 cross-module and 9 ML passed; 2 opt-in live smoke
skipped**. Ruff lint/format (85 files), frontend lint/format/types/build, schema export
and fixture generator checks passed. Transcript: `evidence/P4_PHASE04_RECHECK.txt`.
Schema checks verify existing draft consistency only, not new schema approval.
No UI/browser/device run or screenshot in this phase. No dependency changes.

Independent candidate/contract tests ready; real PoseSequence adapter, full canonical
landmark fixtures, C0 approval, real A2/A4 and P1 orchestration remain BLOCKED.
No other phase executed; later existing work preserved. No push/merge, shared freeze,
public route, participant collection or external handoff. Loh Su Ting must personally
verify/explain disclosed AI-assisted work under actual lecturer policy; no sign-off
or permitted-use approval fabricated.
