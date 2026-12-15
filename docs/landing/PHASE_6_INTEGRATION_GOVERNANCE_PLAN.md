# Phase 6 — Integration Governance

**Status:** IN PROGRESS  
**Master owner:** Chat 00  
**Parent baseline:** Phase 5 accepted dependency audit, commit `9dfbf4f9ebc57346fd9f16baf4fe048f0a63e2f9`  
**Contract baseline:** Landing v1.0.0 — immutable unless a versioned contract change is explicitly authorized.  
**Execution policy:** Implement and verify integration controls phasewise. Owner approvals, independent reviews and merge authorization remain deferred to the final approval pass. This phase does not authorize merging to `main`.

## 1. Purpose

Define and operationalize how independently owned workstream changes are integrated into a coherent Companion OS landing experience without duplicate implementations, protected-file conflicts, contract drift, branch-lineage damage or premature activation of privileged runtime behavior.

Phase 6 governs integration mechanics and evidence. It does not replace workstream implementation, security assessment (Phase 7), QA acceptance (Phase 8), or release governance (Phase 9).

## 2. Integration invariants

1. **Single owner per component/shared file.** Workstream ownership recorded in Phase 4 remains authoritative. Chat 00 coordinates central composition-root and cross-workstream files.
2. **Producer-owned interfaces.** Consumers integrate through published typed interfaces and frozen v1.0.0 schemas; they do not reimplement producer logic.
3. **No implicit authority.** Browser UI, avatar, voice adapter and model output cannot assign actor identity, owner, access tier, permissions, approval status or task state.
4. **Fail closed.** Missing identity, policy, capability metadata, unsupported schema, stale event or unavailable dependency must not silently enable privileged behavior.
5. **Preserve branch lineage.** Do not retarget, rebase, cherry-pick or merge a stacked PR without a fresh ancestry and changed-file review.
6. **Integration is not approval.** Technical integration evidence does not constitute owner sign-off, independent review, merge authorization or production acceptance.
7. **No mainline merge during implementation.** Keep changes reviewable on dedicated branches/PRs until the final approval pass.
8. **No false evidence.** Every claimed test/CI result must identify the exact commit SHA, command/workflow and actual conclusion.

## 3. Integration ownership

| Surface | Responsible owner | Integration rule |
|---|---|---|
| Public landing route composition and UI shell | WS-02 | Owns landing presentation and composes producer interfaces; does not duplicate auth, voice, task or capability execution logic. |
| 3D renderer, model and animation lifecycle | WS-01 | Owns renderer internals and avatar event projection; task state remains server-authoritative. |
| Intelligence gateway and task orchestration | WS-03 | Owns Landing orchestration adapter/lifecycle; canonical capability execution remains in existing agent runtime and gated by Chat 00 decisions. |
| Speech recognition/voice lifecycle | WS-04 | Owns voice adapter and transcript lifecycle; transcript confirmation submits through the normal conversation path. |
| Capability-card projection | WS-05 | Owns card presentation adapter; consumes trusted server metadata and never grants permissions. |
| Guest/principal identity and session lifecycle | WS-06 | Owns guest issuance/resolution and identity lifecycle; consumers receive trusted server-resolved actor context. |
| Independent integration/conformance tests | WS-07 | Owns independent cross-workstream test suites and integration evidence; does not silently change producer implementation. |
| Composition root, central route registration, cross-cutting integration | Chat 00 | Owns central registration and cross-workstream decisions; changes must be isolated and traceable. |

## 4. Integration sequence and gates

| Wave | Integrates | Entry conditions | Exit evidence |
|---|---|---|---|
| I-0 — Branch readiness | Existing PR stacks #37/#49, #38/#40/#42, #50/#52, plus #44/#47/#48/#51 | Fresh head/base SHA, merge-base, changed-file and stale-base audit | Branch topology record; conflicts/overlaps assigned; no unreviewed retargeting |
| I-1 — Shared foundations | WS-02 design system/shell and WS-01 renderer contract | Existing workspace routes preserved; shared-file owners confirmed | Buildable foundation candidate; route and renderer contract tests |
| I-2 — Identity boundary | WS-06 actor resolver with WS-03 consumer integration | Guest/principal actor contract implemented; guest restrictions explicit | Principal compatibility and guest-denial tests; no client-selected actor |
| I-3 — Task/runtime boundary | WS-03 gateway, lifecycle, persistence and Chat 00 route registration | Trusted actor context available; frozen API/event schemas pass | Route/auth/schema/idempotency/lifecycle evidence; capability invocation remains disabled unless separately authorized |
| I-4 — Modalities and presentation | WS-04 voice, WS-01 avatar events, WS-05 capability projection, WS-02 composition | Producer adapters stable and typed | Transcript confirmation, task-state projection, trusted card metadata and UI integration tests |
| I-5 — Integrated candidate | All producer slices + WS-07 harness | Exact candidate commit set and dependency versions recorded | Reproducible integration report, cross-workstream test results and unresolved-defect register |

A wave cannot be declared complete solely because a PR exists or its branch is mergeable. Required exit evidence must be attached to the exact candidate SHA.

## 5. Required integration manifest

For every integration candidate, record:

- candidate branch and full commit SHA;
- source PR number, workstream owner and exact head SHA for each included slice;
- base SHA and merge-base for each source branch;
- ordered integration/merge strategy and reason for any deviation from the Phase 5 stack;
- changed-file list and shared-file owner confirmation;
- frozen contract/schema version and schema blob hashes;
- backend/frontend build and test workflow run IDs, exact tested SHA and conclusion;
- feature flags/default-off status for incomplete or privileged features;
- unresolved conflicts, regressions, security questions and rollback/revert commit;
- explicit statement that integration evidence is not final approval or merge authorization.

## 6. Cross-workstream interface rules

- WS-06 is the sole producer of trusted guest/principal actor context. WS-03 and other consumers must not parse identity from client-provided fields or independently mint sessions.
- WS-03 owns server task lifecycle and event sequencing. WS-01 may render task-related visual state but cannot author task status.
- WS-04 produces user-confirmable transcript input. It does not create a second task admission or identity path.
- WS-05 projects server-provided capability metadata and policy state. It cannot infer permission from labels, model text or card visibility.
- WS-02 composes these adapters without duplicating their state machines or privileged API clients.
- WS-07 validates the seams independently and records failures without changing producer contracts unilaterally.
- Central route registration in `backend/app/main.py` remains a Chat 00-owned, separately reviewable integration change.

## 7. Known integration risks carried forward from Phase 5

- PR #37 branch comparison reported divergence against the current Phase 2 ref; verify ancestry before any combination.
- PR #48 and #51 use an older Phase 4 base and reported `mergeable=false`; reconcile explicitly, not by automatic retargeting.
- WS-01 #49 is stacked on #37; WS-02 #40/#42 are stacked on #38/#40; WS-06 #52 is stacked on #50.
- WS-03 lacks demonstrated database-atomic idempotency and durable worker recovery; guest operations remain unavailable until WS-06 resolver is integrated.
- WS-04 exact-head CI, transcript/UI integration and physical-device evidence remain open.
- WS-05 has no dedicated implementation PR in the Phase 5 inventory.
- WS-07 has architecture/fixture work but no complete integrated runtime E2E evidence.
- Shared renderer, workflow, route/bootstrap, auth and central backend registration files require explicit ownership coordination.

These are tracked integration dependencies, not silently waived.

## 8. Integration defect protocol

1. Record defect with exact candidate SHA, affected interface/file, reproducible steps, expected/actual behavior and severity.
2. Assign correction to the workstream that owns the faulty component.
3. If the defect crosses ownership boundaries, Chat 00 records the integration decision and a single accountable producer.
4. Do not patch another workstream's protected component as a shortcut.
5. Re-run the smallest relevant test, then affected integration suites, on the new exact SHA.
6. Preserve a link between defect, fix commit, verification run and candidate manifest.
7. Security/privacy/authorization defects block integration regardless of UI completeness.

## 9. Phase 6 execution checklist

- [x] Phase 6 branch created from the accepted Phase 5 documentation head.
- [x] Integration invariants and owner boundaries documented.
- [x] Integration waves and entry/exit gates documented.
- [x] Candidate integration manifest requirements documented.
- [x] Cross-workstream interface rules and defect protocol documented.
- [ ] Refresh exact PR heads/bases/changed-file sets immediately before each actual integration operation.
- [ ] Establish first integration candidate manifest with exact source SHAs and verification evidence.
- [ ] Reconcile stale/diverged PR bases without unapproved retargeting.
- [ ] Demonstrate integrated producer interfaces and Chat 00 central registration on a reviewable candidate branch.
- [ ] Record exact-SHA build/test evidence and unresolved integration defects.
- [ ] Chat 00 Phase 6 acceptance.

**Phase 6 remains IN PROGRESS.** This initial commit establishes governance and integration sequence only. It does not claim any workstream runtime has been integrated, any test has passed, any approval has been obtained, or any PR is authorized to merge.
