# Research Lab verification

The evaluator opens `/research` through the shared application shell. P1 registered both
benchmark GET routes in #48. Phase E merged in #47 at `b4313b7`. The Research Lab
uses the shared session and HTTP client. Only the central service reads the publication
registry. Keep real m07 evidence private pending explicit project/data-owner confirmation.

## Reading a comparison

Select the dataset, then the version and split if several groups exist. Group identity
and coverage are checked by the backend against the fingerprint and split hash. The
client rejects conflicting coverage, mixed fixture and real responses, and excludes
ambiguous run IDs. Multiple runs of one model remain inspectable without selecting a winner.

- The chart and accessible table use MAE for KIMORE or Macro-F1 for m07. Participant-cluster
  95% intervals describe the fixed out-of-fold predictions. Ten people in the source
  m07 study limit precision. Repeated episodes are correlated.
- Pairwise differences subtract pooled estimates within the same group. The current
  contract omits paired bootstrap intervals. The UI makes no significance claim.
- Actual labels index rows, predictions index columns. Accuracy is the diagonal
  divided by the total. Precision divides each diagonal entry by its column total
  and defaults to zero for a never-predicted class. False flags are cell 01 and
  missed suboptimal repetitions are cell 10. Recall and intervals come from the service.
  Missing counts suppress derived values.
- Open Details to re-read the run and copy its version, split, model, seed, commit,
  run ID and registry reference. Dates, training curves, compute resources, hashes,
  individual diagnoses and paired intervals are outside the response. See
  [reproduction](REPRODUCTION.md) for offline verification.
- KIMORE recording linkage remains unresolved. P3 rule evidence and device experiments
  remain separately gated. No result changes live practice feedback.

## Repeat the checks

From the repository root with the standard backend virtual environment, frontend
dependencies, Python Playwright and installed Chrome available, run

```powershell
python frontend/tests/browser/verify_research_lab.py
Set-Location frontend
npm run lint
npm run typecheck
npm run test -- --pool=threads --maxWorkers=1
npm run build
npm run format:check
```

Use a clean LF checkout for Prettier. Local verification passed 337 frontend tests.
The Chrome test launches loopback Vite and Uvicorn with temporary SQLite accounts.
It expects the current registry to be empty. Revisit that assertion only after an
authorized release. The second pass injects a temporary repository of three fabricated
manifests using the existing backend test builders. Display intervals are illustrative.
No credentials, fixtures or screenshots belong in the real evidence registry.

| Check | Observed |
| --- | --- |
| Signed out, trainee, supervisor on list and detail | 401, 403, 403 |
| Evaluator on central registry | 200 empty list, 404 unknown run |
| Evaluator on temporary fixture registry | 200 list, 200 selected detail, synthetic label |
| Chrome at 1440, 820 and 390 pixels | Page and table cells fit, run dialog opens |
| Component tests | Loading, publication disabled, unavailable evidence, expired session, forbidden, service errors, missing metrics and populated states |

Screenshots are local under ignored `ml/data/phase-f-{central,synthetic}-{width}.png`.
Only the synthetic set illustrates populated results.
