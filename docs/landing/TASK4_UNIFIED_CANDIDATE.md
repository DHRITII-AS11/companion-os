# Task 4 — Unified Landing Candidate and Final Conformance

## Purpose

Create one draft integration candidate containing the independently implemented Landing workstreams and the current WS-07 conformance/release-evidence harness. This is a composition checkpoint, not an approval, release-readiness assertion, merge, deployment, or production-enablement decision.

## Source lineages synchronized

| Area | Source evidence | Candidate content |
|---|---|---|
| Chat 00 composition | PR #75, base composition head `71ffe21b584a4f50512a268fbab5312e2a442dd3` | Existing composition root, router registration, startup recovery handoff and CI orchestration retained as the base lineage |
| Chat 03 + Chat 06 guest A0 | PR #100 head `eb0145ed2f35bd2ee91b5eb3d299a358edb75879` | Guest resolver, isolated guest-trial persistence, ordered migrations, identity-only A0 endpoint and fail-closed guest boundary inherited through PR #102 |
| Canonical capability runtime | PR #102 head `9591b1235ad8a39542da7c0cc828c987e522cb0c` | Principal-scoped read-only capability registry, policy, plan-bound approval consumer and typed executor |
| Chat 02 public Landing shell | PR #98, included through PR #104's stacked frontend lineage | Public Landing router/experience and authenticated workspace route |
| Chat 05 CapabilityExplorer | PR #103 head `ba1b86251eae0c81a6f452f4b6966dab6e0dd38d` | Authenticated capability explorer, strict API envelope validation and public/authenticated boundary tests |
| Chat 01 + Chat 04 voice/avatar | PR #104 head `9743bf65eabd7dffd82d486631ddaf0044d3625d` | Single-owner audio bridge, cumulative segment clock, renderer event contract, VAD barge-in, transcript confirmation and lifecycle tests |
| Chat 01 renderer QA | PR #95 head `35cb320e301a02996379858410833f18f51516c7` | Phase 12 renderer performance QA tests and documentation |
| Chat 07 conformance/release evidence | PR #97 head `33e24afd4df946e38e2b6abcb8550bc74a20dcee` | Real-composition tests, Phase 4 runner, Phase 5 evidence schema/validator/tests and blocked starter manifest |

## Preserved security and ownership constraints

- Guest access remains identity-only/A0. Guest model, tools, agents, uploads, integrations and principal-owned task persistence remain disabled.
- Capability discovery/execution remains feature-gated and off by default. The registered capabilities are bounded, principal-scoped, read-only A1 operations; no higher-risk action is enabled.
- The capability explorer is presentation-only and does not authorize invocation.
- Confirmed voice transcripts use the authenticated Landing task-admission adapter with `suggest_only`; no task is admitted before explicit transcript confirmation.
- Chat 04 remains the only speech playback owner. The renderer follows the same audio element and does not create duplicate audio.
- Chat 00 composition/workflow ownership and all workstream file ownership boundaries remain unchanged.
- No producer PR has been merged, retargeted, force-updated or closed as part of this candidate assembly.

## Verification status

**Pending exact-candidate CI.** The source PRs have individual exact-head CI evidence, but that evidence is not a substitute for testing this unified candidate SHA. Required checks are the complete backend suite, SQLite/PostgreSQL migration checks, frontend build and browser/accessibility suite, and the WS-07 real-composition/release-evidence suites.

The Phase 5 manifest is intentionally a blocked starter. The required release gates—integrated backend/frontend E2E, guest boundary, trusted capability policy, task stream/reconnect, Companion/voice lifecycle, security negative matrix, privacy/retention, accessibility/resilience, durability/concurrency and supported-device matrix—must not be marked passing without evidence tied to the exact candidate SHA. Physical microphone/device sign-off remains a human gate.

## Decision

Keep the unified candidate draft/open/unmerged. Do not enable guest execution or capability execution, approve, merge, deploy, or claim release readiness until exact-head automated verification, independent Chat 07 review and the human/device gates are complete.
