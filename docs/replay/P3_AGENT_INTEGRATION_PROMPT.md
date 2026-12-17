# Prompt for the P3 development agent

Work within P3's assigned modules. Read the lecturer's instruction, submitted
proposal, requirements v0.2, contribution rules and the
[P3 guide](P4_INTEGRATION_GUIDE_FOR_P3.md). Inspect P3's actual PreparedPair
and P4's bound adapter. Review the
[shared checklist](P4_SHARED_INTERFACE_APPROVAL_CHECKLIST.md) as the confirmed baseline. Raise changes with affected
owners before changing shared interfaces.

Supply quality, landmark mapping, original times and IDs, masks, features and
calibration provenance from the existing P3 pipeline. Reuse P4's bound
orchestration for DTW and original-time pause. Pass the measured or unavailable
pause to existing fuzzy reasoning. Confirm projection and both exercise views
with P1. Preserve rejection reasons and null values.

Do not duplicate DTW or pause, rewrite P4-owned code, or invent approved
fixtures. Document requested P4 changes and coordinate with P4. Add integration
and regression tests for both exercises, source binding, missing frames,
quality rejection and unavailable calibration. Record actual results and AI use.
Make small meaningful commits and follow team review. Do not merge unreviewed
work into main.
