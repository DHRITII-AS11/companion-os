# Landing Governance Documentation Index

This directory is the source of truth for the Companion OS Living Intelligence Landing initiative. Keep implementation status separate from technical verification, acceptance, approval, merge and deployment status.

## Master phases
- Phase 0–5 baseline and accepted governance records: see PROJECT_STATUS.md and historical phase plans.
- Phase 6 integration governance: see the Phase 6 plan and live blocker ledger; it remains BLOCKED.
- Phase 7 security and AI governance: security plan, live audit, route/persistence inventory and security findings register.
- Phase 8 QA and acceptance: QA implementation plan, acceptance journeys and evidence templates.
- Phase 9 release and deployment: release implementation plan and release evidence template.
- Phase 10 documentation and project memory: documentation policy and templates.

## Workstreams
Use workstreams/WORKSTREAM_STATUS_TEMPLATE.md to maintain WS-01 through WS-07. Each workstream owner must update their own implementation record; Chat 00 does not infer completion from another workstream's historical report.

## Architecture decisions
Use decisions/ADR_TEMPLATE.md for new architecture decisions. Preserve prior decisions and create a superseding ADR when a decision changes.

## Evidence vocabulary
- IMPLEMENTED: code or artifact exists.
- TESTED: a relevant test command ran.
- VERIFIED: exact-head CI or reproducible external evidence passed.
- ACCEPTED: collective final approval has been recorded.
- DEPLOYED: a named environment runs the recorded artifact SHA.

Never upgrade one state to another without the corresponding evidence.
