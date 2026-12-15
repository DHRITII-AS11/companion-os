# WS-07 Phase 2 — Contract Conformance Implementation

**Implementation status: COMPLETE.** The WS-07-owned conformance suite and repeatable runner are implemented on `feat/chat07-phase2-contract-conformance-baseline`. This is an implementation milestone, not a claim that all contract checks pass or that CI/release acceptance is complete.

**Contract baseline:** Landing v1.0.0, Chat 00 PR #39 head `3632a55ceac6a88bedc436af09754bc01b23c719`.  
**Scope:** `tests/landing/**` only.  
**Test inventory:** 47 parametrized/standalone cases.

## Implemented

- Inventory and structural checks for all 12 Draft 2020-12 schema documents.
- Positive minimal fixtures and negative required-field / unknown-property cases.
- Principal-versus-guest identity separation and client-authority-field rejection.
- Approval binding and task/event envelope invariants.
- Fail-closed policy, guest A0 restrictions, idempotency, timeout reconciliation and provisioning-credential contract assertions.
- Semver regression checks for all three version fields.
- Reuse of the canonical `scripts/validate_landing_contracts.py` validator; no competing canonical validator is introduced.
- Reproducible shell runner at `tests/landing/run_contract_conformance.sh`.

The fixture helper is intentionally limited to keywords present in this schema baseline and fails closed on unsupported schema keywords. It is not represented as a general JSON Schema implementation.

## Known source-contract defect (Chat 00 ownership)

The pinned source schemas currently reject valid SemVer `1.0.0` in:
- `approval.schema.json#/properties/capability_version`
- `capability.schema.json#/properties/version`
- `task.schema.json#/properties/plan/properties/steps/items/properties/capability_version`

The regression assertions intentionally remain strict; WS-07 does not rewrite Chat 00-owned source contracts or weaken these checks. The affected fixture tests will expose this source defect until the canonical schemas are corrected.

## Verification and integration status

- All 12 schemas were fetched and parsed during implementation.
- Static inspection confirmed the current schemas use only the assertion keywords handled by the focused fixture validator.
- **The Python suite has not been executed in a full repository checkout.** No test-pass count is claimed.
- The existing workflow does not include root `tests/**` in its path filters and runs pytest from `backend/`; therefore this suite is not yet executed by the existing CI workflow.
- The branch is based directly on the canonical contract baseline so the schemas, docs and canonical validator are present in the checkout. CI activation remains a shared-workflow integration item.
- Cloudflare preview status is not treated as test evidence.

## Phase 2 implementation checklist

- [x] Implement schema inventory and structural conformance coverage for all 12 schemas.
- [x] Implement positive and negative fixtures.
- [x] Implement identity, authority, approval, event and policy assertions.
- [x] Reuse the canonical validator.
- [x] Add strict regression checks for the discovered SemVer defect.
- [x] Base the implementation branch on the canonical contract baseline.
- [x] Add a reproducible local runner.
- [ ] Execute the suite in a full repository checkout and resolve implementation defects.
- [ ] Correct the three canonical SemVer patterns in the Chat 00-owned contract source.
- [ ] Wire the suite into CI and record exact-head workflow evidence.

**Result:** WS-07 Phase 2 implementation is complete. Contract correction, test execution evidence and shared CI wiring are tracked as integration/verification follow-through; no merge or release approval is requested here.
