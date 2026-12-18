# Phase 11A acceptance preparation

All production cases below are **BLOCKED / NOT RUN** until the actual services,
approved protocol and relevant owner are available. Record failures as well as
passes. Existing evidence and historical matrices remain unchanged.

## A1 and A2

Use [the ten-run matrix](P4_PHASE11A_A1.csv) for five runs per exercise. For each
approved adult-protocol run, select the approved reference revision, capture,
validate, analyse, inspect both replay modes, save, restart/reload, then have an
authorized supervisor open and annotate. Record each outcome and evidence locator.
An incomplete or rejected run cannot count toward 10/10. Do not collect recordings
without the approved adult-participant protocol. Keep restricted material local
and publish only permitted de-identified aggregates.

For A2, run the following scenarios in the integrated application and record
expected versus actual, timestamp, tested commit, environment and evidence.

| Scenario | Expected outcome |
|---|---|
| Camera permission denied | Explain denial, no capture or invented result |
| Severe occlusion | Quality rejection with reason, no fabricated score |
| Out of frame | Explicit quality reason and unavailable analysis |
| Missing or withdrawn reference | Reject selection or analysis, no silent substitution |
| Unsupported exercise | Reject with clear reason |
| Watch absent or unsynchronised | Approved webcam-only fallback when applicable |
| Live model unavailable | Rules fallback when applicable |
| Missing frames or alignment | Gaps or unavailable state, no invented observations |
| API failure or stale response | Safe error and retry, no previous session content |

Optional Watch and model cases require the relevant gate decision. Record the
decision and mark inapplicable cases with its evidence.

## A4 independent annotation

An independent annotator records the longest interior hold on the original
timeline before viewing detector output. Record uncertainty and the approved
protocol reference in the local annotation record. Lock the annotation and bind
it to the SHA-256 of the exact input. The evaluator checks the declaration and
file binding. A reviewer must verify actual independence and protocol approval.
The target for the 1500 ms case is 1000–2000 ms inclusive. Record unavailable
results separately. Synthetic Appendix B regression remains separate from real
camera acceptance.

The local input JSON contains `provenance` (`SYNTHETIC` or `APPROVED_LOCAL`),
`reference_excursions_deg` and `samples` with `frame_id`, `t_ms`, `angles_deg`
and `continuous_from_previous`. Preserve original IDs, times and gaps. The
annotation contains `input_sha256`, `time_base` set to `ORIGINAL_MS`, `locked_at`
with timezone, `annotator_code`, `protocol_reference`, `independent_of_detector`, `uncertainty_ms`,
and `start_ms` / `end_ms` or both null for no hold. Store sensitive inputs only
in approved local storage.

From the repository root, run with the backend environment

```text
python tests/acceptance/evaluate_p4_pause.py <local-input.json> <locked-annotation.json>
```

The output records versions, input hash, duration, signed and absolute error,
and the 1.5 s window result where applicable. Retain approved aggregate evidence
and record reviewer and limitations separately. Do not treat synthetic output
as independent human annotation.

## A7 and live integration

The opt-in [live tests](../../tests/acceptance/README.md) cover authorized replay,
review round trips, idempotency, conflicts, unauthorized access and deletion.
Use only explicitly disposable test sessions for writes and deletion. After a
service restart, repeat authorized reads and verify original statements and
review events. With P1, inspect linked analysis, review, receipt, cache and export
records after deletion. Confirm raw video storage is off by default. An HTTP
404 alone does not establish linked cleanup. Verify unassigned reviewers,
trainee writes, forged actor fields, cross-session statements and escaped text.

## Usability and target laptop

On the actual target laptop record device model, CPU, RAM, OS, browser version,
power mode, viewport, tested commit, fixture or approved input and run count.
Use keyboard only to select a session, switch modes, seek, pause, change speed,
review an error and submit or reconsider a draft. Record focus order, labels,
pause timeline comprehension and observed issues. Check desktop and narrow
layouts and screen-reader names with a reviewer where available.

For five cold and five warm runs, use browser Performance recording to measure
navigation to usable replay, play/seek response, frame times and dropped frames.
Record each value, median and range, failures and the agreed budget. Measure
authorized API latency separately from renderer time. The local synthetic DTW
CLI measures algorithm time only and cannot establish laptop camera latency.
Use the [device record](P4_PHASE11A_DEVICE.csv) and obtain target-device and
reviewer confirmation before making a performance or usability claim.
