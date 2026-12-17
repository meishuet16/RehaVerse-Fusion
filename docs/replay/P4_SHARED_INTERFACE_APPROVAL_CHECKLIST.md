# Shared interface integration checklist

Status **CONFIRMED**. The requester confirmed the shared v1 baseline for the team
on 17 December 2026. Individual sign-offs were not supplied. P1 coordinates
implementation and records any changes with affected owners. The canonical
specification is [shared contract v1](../contracts/SHARED_INTERFACE_CONTRACT_V1.md).

| ID | Shared rule | Owners and implementation checks |
|---|---|---|
| D-01 | Bind pause to original attempt time and P3 reference excursions. | P3/P4 verify the bound adapter and pause tests. |
| D-02 | Preserve bilateral excursions, absolute and relative lean, pause intervals and versions. | P1/P3/P4 map the shared fields and verify null semantics. |
| D-03 | Strictly increasing times and IDs, masks indexed by received position with explicit IDs and gaps. | P1/P3/P4 reject ambiguous data and test sparse IDs, gaps and coverage. |
| D-04 | Absolute calibrated lean feeds the existing default fuzzy rules. Retain relative lean separately. | P3/P1/P4 verify calibration and both exercise profiles. Missing vertical remains unavailable. |
| D-05 | Use versioned deterministic landmark fixtures with known geometry and expected results. | All owners run shared fixture tests. Synthetic results do not establish real camera acceptance. |
| D-06 | Use the session, MotionMirror and supervisor routes in the shared contract. | P1/P4 connect real authorized resources and test refresh and logout. |
| D-07 | Shared v1 Pydantic source generates JSON Schema and TypeScript. | P1 coordinates runtime adoption and migration. Verify export freshness and compatibility. |
| D-08 | Resolve actors on the server. Check ownership or assignment for each resource. Conceal inaccessible resources with 404. | P1/P4 implement authorization, review transactions and denial tests. Return 401 without identity. |

The shared rules are confirmed. Production services, real projection profiles,
credentials and persistence still need implementation. Raise any incompatibility
with the affected owners and record the agreed change before changing the contract.
Run `python scripts/export_shared_contract.py --check` and
`python -m pytest tests/contracts/test_shared_contract_v1.py -q` from the root
with the backend environment. See the [phase plan](P4_C0_INTERFACE_FIRST_ROADMAP.md).
