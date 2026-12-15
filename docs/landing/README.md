# Landing Governance Documentation Index

This directory is the source of truth for the Companion OS Living Intelligence Landing initiative. Keep implementation status separate from technical verification, acceptance, approval, merge and deployment status.

## Master phases
- Phases 0–5: baseline and accepted governance records; see `PROJECT_STATUS.md`.
- Phase 6: integration governance; remains BLOCKED.
- Phase 7: security and AI governance plan, live audit, route/persistence inventory and findings register.
- Phase 8: QA strategy, 12 acceptance journeys, exact-SHA evidence and manifest validation.
- Phase 9: release/deployment controls, machine-readable evidence validator and release templates.
- Phase 10: documentation policy, workstream backfill register and ADR records.

## Workstreams and decisions
- `workstreams/README.md` records WS-01–WS-07 backfill requirements and current refresh disposition.
- `workstreams/WORKSTREAM_STATUS_TEMPLATE.md` is maintained by each producer owner.
- `decisions/ADR_TEMPLATE.md` and `decisions/ADR-*.md` preserve append-only decisions.

## Evidence vocabulary
- IMPLEMENTED: code or artifact exists.
- TESTED: a relevant test command ran.
- VERIFIED: exact-head CI or reproducible external evidence passed.
- ACCEPTED: collective final approval has been recorded.
- DEPLOYED: a named environment runs the recorded artifact SHA.

Never upgrade one state to another without corresponding evidence.
