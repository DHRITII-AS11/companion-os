# Chat 05 — Capability Discovery Acceptance

**Phase:** 15 — Acceptance  
**Status:** Automated Chat 05 acceptance checks implemented. Cross-workstream sign-off remains intentionally deferred.

## Automated acceptance coverage

The acceptance suite composes the implemented consumer pipeline:

1. Normalize a trusted guest projection using Landing v1.0.0 metadata.
2. Reject untrusted/unknown actor audience values.
3. Merge only validated persisted status onto known capability IDs.
4. Apply explicit in-memory preference ranking.
5. Apply bounded Chat 03 intent ranking.
6. Search the current ranked view.
7. Build truthful details/preview projection.

Assertions verify:
- Guest projection accepts only explicit A0 + guest_allowed records.
- No private permission metadata is exposed in the presentation model.
- Status is shown only when supplied by a valid persisted projection.
- Preferences and intent never reduce catalogue cardinality.
- Search is a view filter, not an eligibility change.
- Missing preview and destination remain metadata-only.
- Confirmation requirements remain visible and delegated to the owning module.

## Acceptance boundary

The suite validates Chat 05-owned behavior. It does not claim:
- Live Chat 03 intent/status transport.
- Chat 06 authorization or guest policy implementation.
- Chat 02 global shell/theme integration.
- Chat 07 end-to-end composition or release acceptance.
- Real module preview content or navigation where no verified route is supplied.

## Manual acceptance deferred

Cross-workstream visual review, policy verification, deployment checks and formal approvals remain deferred until all implementation workstreams have completed.
