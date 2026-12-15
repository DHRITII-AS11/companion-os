# Phase 4 — Workstream Execution Register

**Status:** IN PROGRESS — CHAT 00 CHARTERS COMPLETE; OWNER ACKNOWLEDGEMENTS AND MAPPINGS PARTIALLY COMPLETE  
**Baseline:** Phase 2 contracts v1.0.0; Phase 3 governance accepted  
**Charter:** `PHASE_4_WORKSTREAM_EXECUTION_PLANS.md`  
**Mapping audit date:** 2026-12-15  
**Scope:** Current repository PR/branch evidence checked on 2026-12-15. PR existence or CI success is not owner acknowledgement or workstream acceptance.

## Workstream mapping

| Workstream | Owner | Observed PRs / branches | Mapping decision | Phase 4 owner acknowledgement |
|---|---|---|---|---|
| WS-01 | Chat 01 | #35 audit/spec; #37 Phase 1 architecture and renderer/GLB pipeline; #49 Phase 2 character model branch `feat/ws01-phase2-character-model`. | Mapped. #37 changes protected `frontend/src/components/Companion3D.tsx` and CI workflow; explicit Chat 00 coordination/review remains required. #49 is stacked on #37 and defers identity sign-off/physical-device acceptance. | PENDING — no explicit charter acknowledgement located |
| WS-02 | Chat 02 | #38 design system; #40 public landing shell; #42 hero; #48 acknowledgement branch `feat/landing-ws02-phase4-ui-state`. | Mapped. #48 explicitly acknowledges charter, boundaries, dependencies, no out-of-scope authorization and v1.0.0 baseline. Existing #38/#40/#42 bases remain unchanged; Phase 5 must resolve overlapping styles/ancestry. | ACKNOWLEDGED — Chat 02, recorded in #48 |
| WS-03 | Chat 03 | #41 Phase 0 audit; #44 Phase 1 intelligence gateway, branch `feat/landing-ws03-intelligence-gateway`, head `c0c93786c98c57773d723c6b618a71b52b8f844b`. | Mapped. Chat 00 posted five explicit integration decisions on #44 comment #7726777750. Router registration remains Chat 00-owned; canonical agent runtime reused; capability execution remains fail-closed; actor resolver remains Chat 06-owned. | PENDING — integration decisions received, but explicit Phase 4 charter acknowledgement not located |
| WS-04 | Chat 04 | Phase 0 issue #45; Phase 1 design commit `049e3031214524e47d451bfad0a34a00c57534a9`; runtime PR #47, branch `feat/chat04-phase2-voice-runtime`, fetched PR head `2cf126cdf6919ec2ccffdac0c2ed9c5b71410f34`. | Mapped. Chat 00 approved Phase 1 design and authorized bounded runtime implementation in #45 comment #7726144100. #47 confirms exclusive Chat 04 ownership of recognition, locale selection and voice lifecycle; current head CI was not verified green. | PENDING — scope/ownership evidence exists; explicit Phase 4 charter acknowledgement and full mapping declaration not located |
| WS-05 | Chat 05 | No dedicated WS-05 PR/branch identified in current open-PR search. | Charter ready. Need owner acknowledgement, active branch/PR or explicit none, and first-slice/dependency declaration. | PENDING |
| WS-06 | Chat 06 | #50 Phase 0 identity audit; #52 Phase 1 identity architecture, branch `feat/chat06-phase1-identity-architecture`. | Mapped. #52 is architecture documentation, not guest runtime implementation or a Phase 4 charter acknowledgement. Identity runtime, actor resolver and guest restrictions remain Chat 06-owned. | PENDING — no explicit Phase 4 charter acknowledgement located |
| WS-07 | Chat 07 | #51 Phase 1 integration architecture, branch `feat/chat07-phase1-integration-architecture`. | Mapped. #51 documents schema fixture pinning, conformance/security test matrix and dependency mapping. It explicitly defers cross-workstream integration to Phase 5; no CI success or runtime tests claimed. | PENDING — no explicit Phase 4 charter acknowledgement located |

## Cross-workstream decisions already recorded

- **WS-01:** Chat 01 owns renderer/model lifecycle and avatar asset pipeline. Shared `Companion3D.tsx` and CI workflow changes require Chat 00 coordination. Chat 02 consumes the approved renderer surface; Chat 04 owns speech lifecycle and recognition.
- **WS-02:** Chat 02's acknowledgement is recorded in PR #48. WS-02 does not own task transport, voice recognition, capability registry/policy, renderer internals or identity.
- **WS-03:** Chat 00's five integration decisions are recorded in PR #44 comment #7726777750. Chat 00 owns central router registration; Chat 03 owns Landing orchestration; existing agent runtime remains canonical; Chat 06 owns actor resolution; Chat 07 owns independent conformance tests.
- **WS-04:** Chat 04 exclusively owns speech recognition, multilingual processing and voice lifecycle. No other workstream may introduce a duplicate speech-recognition adapter or independently own voice lifecycle.
- **WS-05:** Chat 05 owns capability discovery presentation/cards and status/eligibility view models. It must not implement backend registry, policy or direct arbitrary tool execution.
- **WS-06:** Chat 06 owns guest-session issuance/lifecycle, principal/guest actor resolution and backend-enforced guest restrictions. Chat 03 consumes a trusted resolved actor context; UI state is not authorization.
- **WS-07:** Chat 07 owns independent API/event/identity/capability conformance and cross-workstream test evidence. Producer workstreams own their production modules and focused tests.

## Branch and PR topology observations

- Open PRs observed include #35, #37, #38, #40, #41, #42, #44, #46, #47, #48, #49, #50, #51 and #52.
- #48 is a dedicated WS-02 Phase 4 acknowledgement PR.
- #47 is the WS-04 runtime implementation PR; its fetched current head is `2cf126cdf6919ec2ccffdac0c2ed9c5b71410f34`. The PR description references an earlier head; use fetched current head for subsequent verification.
- #49 is stacked on WS-01 Phase 1 PR #37.
- #50/#52 are Chat 06 audit/architecture PRs; #51 is Chat 07 architecture PR.
- Existing PR bases and dependency topology have not been mass-retargeted, merged or closed. Phase 5 must derive sequencing from actual base/head relationships and changed-file overlaps, not PR numbering.
- Phase 4 documentation PR #46 head is `ec79aa2f3a260817c9653ef778bb59c36e04f442`; exact-head pull-request GitHub Actions run `49482255218` completed SUCCESS. Cloudflare preview for this documentation head failed/not deployed; this is not GitHub Actions CI and no deployment is claimed.

## Required owner acknowledgement

Each Chat 01–07 must explicitly confirm:
1. Acceptance of its Phase 4 charter and owned path boundaries.
2. Active branch and PR number(s), or explicitly state none exists yet.
3. Any necessary out-of-scope files, rationale and requested authorization.
4. Current blockers and dependencies.
5. Phase 2 v1.0.0 remains the baseline unless a separately approved change exists.

A technical design PR, runtime PR, review comment or CI pass does not substitute for this explicit acknowledgement unless it contains all five declarations.

## Chat 00 completion

- [x] Seven workstream scopes, boundaries, deliverables, non-goals and acceptance criteria documented.
- [x] Cross-workstream interface producers/consumers documented.
- [x] Current active PR/branch mapping refreshed from GitHub.
- [x] Shared/protected-file overlaps and integration risks recorded.
- [x] Existing branch topology preserved.
- [x] Phase 4 charter and register committed in PR #46.
- [x] WS-02 owner acknowledgement recorded.
- [x] WS-03 integration decisions recorded.
- [ ] Explicit owner acknowledgements recorded for WS-01, WS-03, WS-04, WS-05, WS-06 and WS-07.
- [ ] Chat 00 reconciles all acknowledgements and issues final Phase 4 acceptance.

**Formal decision: Phase 4 remains IN PROGRESS. Phase 5 is not authorized until all seven owner acknowledgements are recorded and the remaining branch/PR mappings are confirmed by their owners.**
