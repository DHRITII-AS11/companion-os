# Task 4 — Unified Landing Candidate and Final Conformance

## Purpose

Compose the independently implemented Landing workstreams into one draft candidate. This is a composition checkpoint, not a release approval, merge or production-enablement decision.

## Source lineages synchronized

| Area | Source evidence | Candidate content |
|---|---|---|
| Chat 00 composition | PR #75, base head `71ffe21b584a4f50512a268fbab5312e2a442dd3` | Composition root, router registration, startup recovery and CI orchestration |
| Chat 03 + Chat 06 guest A0 | PR #100 head `eb0145ed2f35bd2ee91b5eb3d299a358edb75879` | Guest resolver, isolated guest-trial persistence, migrations and identity-only endpoint |
| Canonical capability runtime | PR #102 head `9591b1235ad8a39542da7c0cc828c987e522cb0c` | Principal-scoped read-only registry, policy, approval consumer and typed executor |
| Chat 02 public shell | PR #98 lineage | Public Landing router/experience and authenticated workspace route |
| Chat 05 CapabilityExplorer | PR #103 head `ba1b86251eae0c81a6f452f4b6966dab6e0dd38d` | Authenticated explorer, strict API validation and route-boundary tests |
| Chat 01 + Chat 04 voice/avatar | PR #104 head `9743bf65eabd7dffd82d486631ddaf0044d3625d` | Single-owner audio bridge, renderer event contract, VAD interruption and transcript confirmation |
| Chat 01 renderer QA | PR #95 head `35cb320e301a02996379858410833f18f51516c7` | Renderer QA tests and documentation |
| Chat 07 conformance/release evidence | PR #97 head `33e24afd4df946e38e2b6abcb8550bc74a20dcee` | Real-composition suite and Phase 5 evidence framework |

## Preserved security and ownership constraints

- Guest access remains identity-only/A0; guest model, tools, agents, uploads, integrations and principal-owned task persistence remain disabled.
- Capability execution remains feature-gated OFF by default. Only bounded principal-scoped read-only A1 capabilities are registered; no high-risk/write action is enabled.
- CapabilityExplorer is presentation-only and does not authorize invocation.
- Voice task admission is authenticated and `suggest_only`; transcript confirmation is required before task admission.
- Chat 04 owns audio playback; the renderer observes the same audio element and does not create duplicate playback.
- Chat 00 composition/workflow ownership and producer file ownership boundaries are preserved.
- Producer PRs remain separate; this candidate does not merge, retarget or force-update them.

## Exact-candidate automated verification

Candidate branch: `integration/task4-unified-landing-candidate-v1`  
Candidate SHA: `ebf8ed2e7384e10f869104b20de39358e871173d`  
GitHub Actions run #3155: https://github.com/DHRITII-AS11/companion-os/actions/runs/49721588185

All three jobs completed successfully:

- `frontend-build`: production build and Playwright E2E; 76 passed.
- `backend-tests`: 485 passed, 4 skipped; live sandbox 3 passed; OCR 1 passed; SQLite/PostgreSQL migration suite 5 passed.
- `landing-integration`: WS-07 real-composition suite 2 passed.

The initial candidate run #3152 failed due to two missing Chat 05 frontend dependencies. Both were restored from the verified source lineage; the corrected candidate passed #3155. The earlier failure remains part of the audit trail.

## Remaining release gates

The green exact-head CI does not complete the ten mandatory Phase 5 gates. In particular:

- The Phase 5 release-evidence manifest remains a blocked starter.
- The focused Phase 5 validator/test suite still needs a current-candidate execution record.
- Independent Chat 07 review/sign-off remains outstanding.
- Physical microphone, desktop and mobile/device acceptance remains a human task.
- Full task-stream reconnect/replay, security-negative, privacy, durability/concurrency and supported-device evidence must be recorded against this candidate SHA.

## Preview deployment

Cloudflare's PR integration reported candidate SHA `ebf8ed2e7384e10f869104b20de39358e871173d` as **Failed / Not deployed**. No preview URL was issued. The existing production URL is not asserted to contain this candidate. A successful GitHub Actions workflow does not override the failed deployment result.

## Decision

**Unified candidate composition: complete. Exact-head automated CI: PASS. Release acceptance: BLOCKED. Preview: NOT DEPLOYED.**

Keep PR #105 draft/open/unmerged. Do not enable guest or capability execution, merge, deploy to production, or claim release readiness until the evidence gates, independent review, human/device checks and successful preview verification are complete.
