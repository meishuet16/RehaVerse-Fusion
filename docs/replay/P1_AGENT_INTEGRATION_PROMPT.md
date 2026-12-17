# Prompt for the P1 development agent

Work within P1's assigned modules. Read the lecturer's instruction, submitted
proposal, requirements v0.2, contribution rules and the
[P1 guide](P4_INTEGRATION_GUIDE_FOR_P1.md). Inspect current source before changing
anything. Review the [shared checklist](P4_SHARED_INTERFACE_APPROVAL_CHECKLIST.md)
as the confirmed baseline. Record any change requests with affected owners.

Implement the session orchestration, server actor and assignment checks,
versioned storage and authorised retrieval in P1's modules. Reuse the existing
P4 analysis adapter and coordinate review API work with P4. Register the shared routes only when their services exist. Use P4's saved consumer and playback
interfaces for navigation. Optional 3D rendering belongs to P1 and must reuse
the same playback clock. Use the versioned projection supplied by P3.

Use the shared v1 schemas for DTOs. Do not rewrite P4 algorithms or define competing DTOs. If a P4 change is necessary, document the request and coordinate
with P4. Add integration and regression tests for access, persistence,
revisions, retries, rollback, deletion and deep links. Record actual results,
limitations and AI use. Make small meaningful commits and follow the team
review process. Do not merge unreviewed work into main.
