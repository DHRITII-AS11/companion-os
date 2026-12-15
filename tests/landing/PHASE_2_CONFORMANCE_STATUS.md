# WS-07 Phase 2 — Contract Conformance Status

**Status:** IN PROGRESS — 47 parametrized/standalone cases implemented; source-contract defects and CI activation gap recorded.
**Current WS-07 head:** `3646dfa33dcc2ba9561cde43e60071f01f2df0a7` (verify from GitHub before relying on this line).  
**Contract baseline:** Landing v1.0.0, PR #39 head `3632a55ceac6a88bedc436af09754bc01b23c719`.  
**Implementation branch:** `feat/chat07-phase2-contract-conformance`.  
**Scope:** WS-07-owned `tests/landing/**` only.

## Implemented

- `test_contract_conformance.py`: standard-library fixture/conformance checks for the 12 pinned Draft 2020-12 schema documents.
- Positive minimal fixture generation and validation for each schema.
- Negative tests for missing required fields and unknown top-level properties.
- Identity actor separation tests (principal versus guest).
- Task-create request checks that client authority fields are not accepted.
- Approval binding checks for task, step, plan revision, capability version and argument/target digests.
- Event envelope sequence/version checks.
- Contract-text checks for fail-closed policy, guest A0 restriction, idempotency and timeout reconciliation.
- Invokes the existing canonical `scripts/validate_landing_contracts.py`; no replacement was made for its schema inventory/cross-document checks.
- `run_contract_conformance.sh` provides a repeatable local command.

The test helper supports only assertion keywords actually present in the pinned schema set and fails on unsupported keywords. It is a focused fixture harness, not a general JSON Schema implementation.

## Defect discovered in the source contract — owner Chat 00

The semver regex in these three schema fields rejects a standard semantic version such as `1.0.0`:

| Schema | Field |
|---|---|
| `approval.schema.json` | `capability_version` |
| `capability.schema.json` | `version` |
| `task.schema.json` | `plan.steps[].capability_version` |

The fetched pattern contains an over-escaped dot separator (decoded regex contains two backslashes before each dot). The new parametrized regression test explicitly checks `1.0.0` and is expected to fail until Chat 00 corrects the source schema on its contract branch and publishes updated blob SHAs. WS-07 has not modified the Chat 00 contract source or silently weakened the test.

This defect also causes generated positive fixtures for approval and capability metadata to fail. The task snapshot's generated minimal fixture has no steps, while its explicit semver regression case still exercises the nested step field.

## CI activation gap

The current `.github/workflows/daily-os-ci.yml` push and pull-request path filters include `backend/**`, `frontend/**`, `docs/**`, `scripts/**` and selected workflow paths, but not root `tests/**`. Its backend pytest command runs from the `backend` working directory and does not discover `tests/landing/**` by default.

Therefore this WS-07-only branch/PR does not automatically run the new suite in existing CI. The existing canonical schema validator is already called by CI, but the new pytest runner is not. WS-07 is not changing the shared CI workflow in this phase because that file is outside its chartered ownership and is a shared integration surface. CI wiring must be handled in the integration phase with Chat 00's sequencing.

## Verification truth

- All 12 schema files were fetched from the pinned PR #39 head and parsed as JSON.
- A static scan confirmed the schema files use only the assertion keywords supported by this focused test harness.
- The over-escaped semver pattern was independently checked against `1.0.0` and did not match.
- The Python test suite has **not yet been executed** in a repository checkout; no pass count or green CI claim is made.
- PR #53 currently has no GitHub Actions workflow run for its exact head. Its Cloudflare preview is failed/not deployed; that is not a test result and is not a production deployment.
- The Phase 2 runner and test file are committed on the WS-07 branch. The CI activation gap is explicit.

## Phase 2 exit criteria

- [x] Build contract fixture/conformance suite for all 12 v1.0.0 schemas.
- [x] Add positive and negative contract cases.
- [x] Add identity, approval, event and task authority assertions.
- [x] Reuse the canonical repository contract validator.
- [x] Record source-contract defect with exact owner and regression coverage.
- [ ] Chat 00 corrects semver regex in the canonical contract source and updated schema SHAs are pinned.
- [ ] Reconcile branch ancestry so the test PR contains the canonical schema/docs/validator baseline without bypassing the Phase 1 / Chat 00 integration sequence.
- [ ] Execute the suite in a real repository checkout and resolve all failures.
- [ ] Wire `tests/landing/**` into CI through the approved integration change.
- [ ] Record exact-head CI evidence and final Phase 2 acceptance.

**Phase 2 remains IN PROGRESS.** Do not mark complete until the source contract defect is fixed, the suite is actually executed, and CI runs the suite.
