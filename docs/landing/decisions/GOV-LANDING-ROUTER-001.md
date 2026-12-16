# Governance Decision — Landing Intelligence Router Registration

**Decision ID:** GOV-LANDING-ROUTER-001  
**Date:** 2026-12-16  
**Authority:** Chat 00 — Master governance / composition ownership  
**Decision:** **OPTION A — AUTHORIZED for draft integration testing only.**

## Decision
Landing Intelligence router registration in the FastAPI composition root is authorized during the current draft integration/testing stage. The composed application is expected to return **HTTP 200** from `GET /api/v1/landing/capabilities`, with a safe empty catalogue while trusted registry bindings are absent. A 404 assertion for that route is stale for the composed application.

This authorization is deliberately narrow:
- It authorizes route registration and route-level conformance testing on the draft composition branch.
- It does **not** constitute formal composition approval, acceptance, owner sign-off, production authorization, deployment authorization, or permission to merge.
- It does **not** authorize capability execution. Capability invocation remains disabled/fail-closed until canonical registry, policy, approval and executor bindings are separately supplied and authorized.
- Guest access remains principal-only/fail-closed until Chat 06's trusted guest actor integration is complete.
- The capabilities endpoint may report the currently available catalogue/status, but must not enable side effects or bypass authorization.

## Ownership
- **Chat 00:** owns composition-root router registration/startup wiring and this governance decision.
- **Chat 03 / WS-03:** owns Landing Intelligence router, endpoint semantics, schemas and backend intelligence/orchestration implementation under its registered ownership paths. Chat 03 must not independently register its router in the composition root.
- **Chat 07 / WS-07:** owns independent integration/conformance tests. Its composed-app test asserts HTTP 200 and the safe response shape; it must not treat 404 as the desired behavior on the composed app.
- **Chat 00 governance tests:** distinguish an uncomposed/minimal app from actual `app.main:app`; the composed app expects 200. Authentication, principal isolation, guest denial, and fail-closed execution assertions remain mandatory.

## Required alignment
1. Keep the single router registration in `backend/app/main.py` under Chat 00 ownership.
2. Align the composed-app route expectation to 200 and assert the safe response contract.
3. Keep WS-07's independent conformance test consistent with 200; preserve negative tests for unauthorized/guest access and disabled execution.
4. Record this decision in subsequent PR descriptions/status notes. Do not modify Chat 03-owned implementation paths to resolve composition-test mismatches.

## Status
Decision is effective for draft integration testing only. Formal composition approval and all final acceptance/merge/deployment decisions remain deferred. No PR has been approved, merged or deployed by this decision.
