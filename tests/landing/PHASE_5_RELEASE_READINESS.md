# WS-07 Phase 5 — Release Readiness Evidence

**Current disposition (2026-12-16): exact-head automated candidate CI PASS and Cloudflare preview DEPLOYED; release readiness BLOCKED pending complete evidence and independent/human acceptance.**

The evidence schema, fail-closed validator, blocked starter manifest, unit tests and runner exist. The starter manifest is intentionally not release evidence and must not be treated as a completed acceptance package.

## Mandatory gates

| Gate | Required proof | Current disposition |
|---|---|---|
| integrated_backend_frontend_e2e | One candidate completing task submit, stream, reconnect/replay and workspace regression | Partial: exact-head CI green; complete integrated journey evidence not established |
| guest_actor_boundary | Guest A0 allow/deny, expiry, revocation and cross-actor isolation | Partial: identity-only boundary and regression tests exist; complete evidence package pending |
| trusted_capability_policy | Canonical registry, policy, approval and fail-closed execution matrix | Partial: principal-scoped read-only registry exists; feature gate OFF; approval issuer UI/API remains unavailable |
| task_stream_reconnect | Durable task lifecycle, cancellation, monotonic replay and reconnect | Blocked: exact integrated journey evidence not recorded |
| companion_voice_lifecycle | Same session covers task state, renderer/viseme and voice interruption/fallback | Partial: bridge and browser regression tests exist; physical microphone/device sign-off pending |
| security_negative_matrix | Authn/authz, tenant isolation, idempotency abuse, replay, malformed inputs and secret redaction | Partial: focused security tests pass; complete matrix not recorded |
| privacy_and_retention | Consent, retention, revocation and audit-redaction evidence | Partial: existing tests cover selected privacy workflows; candidate-bound full matrix pending |
| accessibility_and_resilience | Keyboard/screen-reader, reduced motion, responsive layout, network loss/retry and fallback | Partial: automated Playwright suite passed; complete manual accessibility/device matrix pending |
| durability_and_concurrency | Idempotency races, worker recovery, concurrent transitions and PostgreSQL behavior | Partial: backend and migration suites pass; full durability/concurrency evidence package pending |
| supported_device_matrix | Supported browser/device, microphone, GPU and performance checks | Blocked: human desktop/mobile/microphone testing required |

## Exact candidate CI evidence

Candidate branch: `integration/task4-unified-landing-candidate-v1`  
Verified candidate SHA: `85657f8f744c24a803e59483082efb164e2cc023`  
GitHub Actions PR run #3191: https://github.com/DHRITII-AS11/companion-os/actions/runs/49813219800  
GitHub Actions push run #3190: https://github.com/DHRITII-AS11/companion-os/actions/runs/49813205081

All three jobs completed successfully on this exact SHA:
- `backend-tests`: PASS (backend compile/contracts, live sandbox isolation, OCR, backend tests and SQLite/PostgreSQL migration suites).
- `frontend-build`: PASS (UX contracts, Chromium browser/accessibility acceptance tests and production build).
- `landing-integration`: PASS (WS-07 real-composition suite and Phase 5 evidence-validator tests).

This is exact-head automated CI evidence only. It does not establish that all ten release gates pass or that the Phase 5 manifest is ready.

## Deployment / preview status

Cloudflare's PR integration reports exact candidate SHA `85657f8f744c24a803e59483082efb164e2cc023` as **Deployed**.

Preview URL: https://ac6c9568-companion-os.dhritii-designs.workers.dev  
Deployment ID: `ac6c9568-dd9c-4ba8-97d5-bc8a92000c2e`

A successful provider deployment is not a substitute for browser, device, microphone or full journey acceptance against the preview; those checks remain pending.

## Required remaining acceptance

1. Record exact-candidate evidence for each automated gate, including complete task submit/stream/reconnect/replay, guest actor isolation, security-negative, privacy/retention and durability/concurrency coverage.
2. Resolve the approval issuer UI/API gap or retain the capability feature gate OFF and document the restricted release scope; no capability execution may be enabled without a verified approval path.
3. Complete human microphone, desktop and mobile/browser checks against the deployed preview, recording device/browser, test case, result and candidate SHA.
4. Obtain independent Chat 07 review/sign-off.
5. Update the release manifest only with evidence that actually exists and references this exact candidate SHA. Keep unperformed or incomplete gates blocked.

Keep all mandatory gates required. Do not mark unverified gates passing, enable guest task execution, enable capability execution, approve/merge, or claim release readiness based solely on CI or deployment status.

## Decision

**Automated unified-candidate CI (SHA `85657f8`): PASS on PR run #3191 and push run #3190. Cloudflare preview deployment: DEPLOYED. Release acceptance: BLOCKED.** This document records evidence and outstanding gates; it does not authorize merge, production deployment or production feature enablement.
