# P4 integration handoff

The two main guides are [P1](P4_INTEGRATION_GUIDE_FOR_P1.md) and
[P3](P4_INTEGRATION_GUIDE_FOR_P3.md). Both use the confirmed
[shared contract v1](../contracts/SHARED_INTERFACE_CONTRACT_V1.md).
The requester confirmed the team baseline. Individual sign-offs were not supplied.

P1 owns session orchestration, server identity, authorization, storage and
navigation. P3 owns quality, geometry, calibration and fuzzy reasoning.
P4 owns DTW, pause, replay, review and QA. Reuse the existing implementations.
Record changes to the shared contract with the affected owners.

The package includes agent prompts, the integration checklist, the phase
plan, shared Pydantic models, generated JSON Schema and TypeScript, and
synthetic JSON examples. Paths follow the repository layout. Use the full
repository for source imports and tests. Runtime services and migrations still
need implementation. P4 remains INTEGRATION_PENDING.

From the repository root with the backend environment run
`python scripts/export_shared_contract.py --check` and
`python -m pytest tests/contracts/test_shared_contract_v1.py -q`.
No real recordings or credentials are included.
