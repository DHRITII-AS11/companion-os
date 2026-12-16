# WS-07 Phase 5 — Release Readiness Evidence

**Current disposition (2026-12-16): framework implemented; release readiness BLOCKED.**

The evidence schema, fail-closed validator, blocked starter manifest, unit tests and runner exist. The starter manifest is intentionally not release evidence and must not be treated as a completed acceptance package.

## Mandatory gates

| Gate | Required proof | Current disposition |
|---|---|---|
| integrated_backend_frontend_e2e | One candidate completing task submit, stream, reconnect/replay and workspace regression | Partial: candidate CI green; full end-to-end journey evidence not established |
| guest_actor_boundary | Guest A0 allow/deny, expiry, revocation and cross-actor isolation | Partial: identity-only boundary and regression tests exist; complete evidence package pending |
| trusted_capability_policy | Canonical registry, policy, approval and fail-closed execution matrix | Partial: principal-scoped read-only registry exists; feature gate OFF; approval issuer UI/API remains unavailable |
| task_stream_reconnect | Durable task lifecycle, cancellation, monotonic replay and reconnect | Blocked: exact integrated journey evidence not recorded |
| companion_voice_lifecycle | Same session covers task state, renderer/viseme and voice interruption/fallback | Partial: bridge and browser regression tests exist; physical microphone/device sign-off pending |
| security_negative_matrix | Authn/authz, tenant isolation, idempotency abuse, replay, malformed inputs and secret redaction | Partial: focused security tests pass; complete matrix not recorded |
| privacy_and_retention | Consent, retention, revocation and audit-redaction evidence | Partial: existing tests cover selected privacy workflows; candidate-bound full matrix pending |
| accessibility_and_resilience | Keyboard/screen-reader, reduced motion, responsive layout, network loss/retry and fallback | Partial: 76 Playwright E2E passed; complete manual accessibility/device matrix pending |
| durability_and_concurrency | Idempotency races, worker recovery, concurrent transitions and PostgreSQL behavior | Partial: backend and migration suites pass; full durability/concurrency evidence package pending |
| supported_device_matrix | Supported browser/device, microphone, GPU and performance checks | Blocked: human desktop/mobile/microphone testing required |

## Exact candidate CI evidence

Candidate branch: `integration/task4-unified-landing-candidate-v1`  
Candidate SHA: `ebf8ed2e7384e10f869104b20de39358e871173d`  
GitHub Actions run #3155: https://github.com/DHRITII-AS11/companion-os/actions/runs/49721588185

- `frontend-build`: success; production build and Playwright E2E, 76 passed.
- `backend-tests`: success; 485 passed, 4 skipped; live sandbox 3 passed; OCR 1 passed; SQLite/PostgreSQL migration suite 5 passed.
- `landing-integration`: success; WS-07 real-composition suite 2 passed.

The earlier run #3152 failed because two Chat 05 frontend dependencies were missing from the first assembly. Those dependencies were restored from the verified source lineage; the corrected exact SHA passed run #3155. The failed run remains historical evidence and is not hidden.

**Important scope limit:** run #3155's landing-integration job runs the WS-07 real-composition test. It does not, by itself, prove that all ten release gates pass or that the Phase 5 manifest is ready. The Phase 5 validator/manifest still requires its own exact-candidate evidence and manual gate records.

## Deployment / preview status

Cloudflare's PR integration reported the build for candidate SHA `ebf8ed2e7384e10f869104b20de39358e871173d` as **Failed / Not deployed**. No PR preview URL was issued. A green GitHub Actions run is not a successful Cloudflare deployment. The existing production URL is not evidence that this candidate is deployed.

## Required remaining acceptance

1. Execute the Phase 5 release-evidence unit suite and template validation on the current candidate; preserve exact command output.
2. Record candidate-SHA-bound evidence for every automated gate; do not infer complete gate coverage from a green aggregate CI run.
3. Complete human microphone, desktop and mobile/browser checks, with device/browser and result recorded.
4. Obtain independent Chat 07 review/sign-off.
5. Diagnose and repair the Cloudflare build failure, then verify a real preview deployment URL against this exact candidate SHA.

Keep all mandatory gates required. Do not mark unverified gates passing, enable guest task execution, enable capability execution, approve/merge, or claim release readiness based solely on CI.

## Decision

**Automated unified-candidate CI: PASS. Release acceptance: BLOCKED. Preview deployment: FAILED / NOT DEPLOYED.** This document records evidence and outstanding gates; it does not authorize merge, production deployment or production feature enablement.
