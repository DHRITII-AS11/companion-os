# Phase 4 — Workstream Execution Register

**Status:** ACCEPTED — CHARTERS, OWNERSHIP BOUNDARIES, REPOSITORY MAPPING AND CHAT 00 COORDINATION DECISIONS RECORDED  
**Baseline:** Phase 2 contracts v1.0.0; Phase 3 governance accepted  
**Charter:** `PHASE_4_WORKSTREAM_EXECUTION_PLANS.md`  
**Mapping audit date:** 2026-12-15  
**Approval policy:** Human/owner approvals, independent reviews and merge authorization are deferred to the final approval pass. They are not prerequisites for sequential implementation planning or execution.

## Workstream mapping

| Workstream | Owner | Observed PRs / branches | Mapping decision |
|---|---|---|---|
| WS-01 | Chat 01 | #35 audit/spec; #37 Phase 1 architecture and renderer/GLB pipeline; #49 Phase 2 character model, branch `feat/ws01-phase2-character-model`. | Mapped. #37 touches protected `frontend/src/components/Companion3D.tsx` and CI workflow; Chat 00 integration coordination required. #49 is stacked on #37; visual identity and physical-device acceptance remain final gates. |
| WS-02 | Chat 02 | #38 design system; #40 public landing shell; #42 hero; #48 acknowledgement branch `feat/landing-ws02-phase4-ui-state`. | Mapped. #48 records charter acknowledgement and boundaries. Existing #38/#40/#42 bases remain unchanged; Phase 5 resolves style overlap and ancestry. |
| WS-03 | Chat 03 | #41 Phase 0 audit; #44 Phase 1 intelligence gateway, branch `feat/landing-ws03-intelligence-gateway`, head `c0c93786c98c57773d723c6b618a71b52b8f844b`. | Mapped. Chat 00's five integration decisions are recorded on #44 comment #7726777750. Chat 00 owns central router registration; Chat 03 owns Landing orchestration; canonical agent runtime is reused; capability execution remains fail-closed; Chat 06 owns actor resolution. |
| WS-04 | Chat 04 | Phase 0 issue #45; Phase 1 design commit `049e3031214524e47d451bfad0a34a00c57534a9`; runtime PR #47, branch `feat/chat04-phase2-voice-runtime`, fetched head `2cf126cdf6919ec2ccffdac0c2ed9c5b71410f34`. | Mapped. Chat 00's bounded runtime authorization is recorded in #45 comment #7726144100. Chat 04 exclusively owns recognition, locale selection and voice lifecycle. Current-head CI/runtime acceptance remains an implementation gate. |
| WS-05 | Chat 05 | No dedicated WS-05 PR/branch identified in current open-PR search. | Mapped as not yet started; charter and owned path are explicit. Chat 05's first implementation slice will be planned against WS-02 design system and WS-03 trusted capability metadata. |
| WS-06 | Chat 06 | #50 Phase 0 identity audit; #52 Phase 1 identity architecture, branch `feat/chat06-phase1-identity-architecture`. | Mapped. #52 is architecture documentation, not guest runtime implementation. Chat 06 owns guest-session lifecycle, actor resolution and backend-enforced restrictions. |
| WS-07 | Chat 07 | #51 Phase 1 integration architecture, branch `feat/chat07-phase1-integration-architecture`. | Mapped. #51 records schema fixture pinning, conformance/security matrix and dependency mapping. Runtime integration tests remain downstream of producer slices. |

## Cross-workstream ownership and integration decisions

- **WS-01:** Chat 01 owns renderer/model lifecycle and avatar asset pipeline. Shared `Companion3D.tsx` and CI workflow changes require Chat 00 coordination. WS-02 consumes renderer interfaces; WS-04 owns speech lifecycle.
- **WS-02:** Chat 02 owns public landing shell, responsive composition and UI presentation. It does not own task transport, voice recognition, capability policy, renderer internals or identity.
- **WS-03:** Chat 00's five integration decisions are recorded in PR #44 comment #7726777750. Chat 00 owns central router registration; Chat 03 owns Landing orchestration; existing agent runtime remains canonical; Chat 06 owns actor resolution; Chat 07 owns independent conformance tests.
- **WS-04:** Chat 04 exclusively owns speech recognition, multilingual processing and voice lifecycle. No duplicate speech adapter may be introduced by another workstream.
- **WS-05:** Chat 05 owns capability discovery presentation/cards and status/eligibility view models. It does not own backend registry/policy or arbitrary tool execution.
- **WS-06:** Chat 06 owns guest-session issuance/lifecycle, principal/guest actor resolution and backend-enforced guest restrictions. UI state is never authorization.
- **WS-07:** Chat 07 owns independent API/event/identity/capability conformance and cross-workstream test evidence. Producer workstreams own their production modules and focused tests.

## Branch and PR topology

- Open PRs observed include #35, #37, #38, #40, #41, #42, #44, #46, #47, #48, #49, #50, #51 and #52.
- #49 is stacked on WS-01 Phase 1 PR #37. #47 is the WS-04 runtime PR; its fetched head is `2cf126cdf6919ec2ccffdac0c2ed9c5b71410f34`.
- #50/#52 are Chat 06 audit/architecture PRs; #51 is Chat 07 architecture PR.
- Existing PR bases and dependency topology have not been mass-retargeted, merged or closed. Phase 5 will derive sequencing from actual base/head relationships and changed-file overlaps, not PR numbering.
- Phase 4 PR #46 head `ec79aa2f3a260817c9653ef778bb59c36e04f442` had exact-head GitHub Actions run `49482255218` SUCCESS.
- Register refresh commit `14aa059a71cd5dabe17589671e89cfcc026fc168` had exact-head pull-request GitHub Actions run `49487605211` SUCCESS. Cloudflare preview for PR #46 was Failed/Not deployed; no deployment is claimed.

## Phase 4 completion

- [x] Seven workstream scopes, owners, boundaries, deliverables, non-goals and acceptance criteria documented.
- [x] Cross-workstream producers, consumers and interface dependencies documented.
- [x] Active PRs/branches mapped using repository evidence; absence of a WS-05 implementation PR recorded explicitly.
- [x] Shared/protected-file overlaps and integration risks recorded.
- [x] Chat 00's required WS-03 integration decisions recorded.
- [x] Existing PR bases preserved; no mass retargeting, merging or closing performed.
- [x] Phase 4 exact-head GitHub Actions verification passed on the latest register commit.
- [x] Owner approvals, independent reviews and merge authorization explicitly deferred to the final approval pass.

**Formal decision: Phase 4 is ACCEPTED as a planning, ownership and repository-mapping phase. This acceptance does not accept runtime implementations, grant new protected-file permissions, approve PRs, or authorize merges. Phase 5 may begin.**
