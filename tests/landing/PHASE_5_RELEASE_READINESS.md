# WS-07 Phase 5 — Release Readiness Evidence Harness

**Status: EVIDENCE FRAMEWORK IMPLEMENTED; product release readiness is not established.**  
**Scope:** WS-07 test-owned paths only.  
**Purpose:** Make hardening and release-readiness claims traceable to one exact candidate SHA, reproducible CI runs and explicit manual evidence.

## Implemented

- `release_evidence.schema.json`: versioned JSON Schema for a release-evidence manifest; its conditional rule makes every mandatory gate explicitly `required: true`, matching the Python validator.
- `validate_release_evidence.py`: standard-library validator for exact commit identity, unique workflow runs/gates, HTTPS run references, evidence references, required gate inventory and candidate-SHA binding. Every mandatory gate is explicitly required=true; the validator rejects attempts to downgrade a mandatory gate to optional.
- `release_evidence.template.json`: intentionally blocked starter manifest; it is structurally valid but cannot pass `--require-ready`.
- `test_release_evidence.py`: positive/negative cases for malformed SHAs, duplicate gates and workflow run IDs, invalid HTTPS workflow URLs, missing evidence, mismatched candidate evidence, optionalized mandatory gates, timezone errors and missing exact-head CI.
- `run_phase5_release_evidence.sh`: repeatable focused test and template-validation command.

## Mandatory evidence gates

| Gate ID | Required evidence |
|---|---|
| `integrated_backend_frontend_e2e` | One combined app candidate; real task submit, stream, reconnect/replay and workspace regression |
| `guest_actor_boundary` | Trusted actor resolver; guest A0 allow/deny, expiry, revocation and cross-actor isolation |
| `trusted_capability_policy` | Canonical registry/policy metadata; no client authority; approval and execution fail-closed matrix |
| `task_stream_reconnect` | Durable task lifecycle, cancellation, monotonic replay and reconnect behavior |
| `companion_voice_lifecycle` | Same Landing session covers task state, renderer/viseme and Chat 04 speech/interruption/fallback |
| `security_negative_matrix` | Authn/authz, tenant isolation, idempotency abuse, replay, malformed inputs and secret redaction |
| `privacy_and_retention` | Data minimization, consent, retention, revocation and audit redaction evidence |
| `accessibility_and_resilience` | Keyboard/screen-reader, reduced motion, responsive layout, network loss/retry and fallback |
| `durability_and_concurrency` | Database-backed idempotency races, worker recovery, concurrent state transitions and PostgreSQL behavior |
| `supported_device_matrix` | Documented supported-browser/device, microphone, GPU and performance checks; manual evidence is explicitly labeled |

## Validation contract

Run:

```bash
bash tests/landing/run_phase5_release_evidence.sh
```

Validate a filled manifest structurally:

```bash
python tests/landing/validate_release_evidence.py path/to/release-evidence.json
```

Require all mandatory gates and a successful GitHub Actions run on the exact candidate SHA:

```bash
python tests/landing/validate_release_evidence.py path/to/release-evidence.json --require-ready
```

A gate marked `pass` must cite at least one evidence item for the exact candidate SHA. `--require-ready` fails closed if any mandatory gate is missing, blocked, failed or not run, or if no successful exact-head workflow run is recorded. Structural validation alone never asserts readiness.

## Current project disposition

The framework is implemented, but the manifest remains blocked until the cross-workstream implementation is integrated. In particular, guest actor resolution, live capability-policy binding, unified backend/frontend task streaming, full Companion/voice composition, concurrency/durability and supported-device evidence remain producer/integration dependencies.

This phase does not approve, merge, deploy, certify security or authorize production release. It prepares a reproducible evidence package for the final human/owner approval pass.


## CI integration checkpoint — 2026-12-15

The Phase 5 unit suite and template validator have been added to the WS-07 focused Phase 4 composition runner, so Chat 00's dedicated `landing-integration` job will execute both suites once the shared workflow is valid.

The current Chat 00 workflow candidate has a job-level conditional using `hashFiles(...)`. GitHub's context-availability reference excludes `hashFiles` from `jobs.<job_id>.if`; exact-head push runs `49567548613`, `49567480879` and `49567731073` failed before creating any jobs. WS-07 reported this to Chat 00 on PR #75 (comment ID `7738957221`). The shared workflow is Chat 00-owned and was not edited here.

Therefore the validator's automated tests are authored but **not yet CI-verified**; the successful PR #90 run uses the separate Chat 04 producer workflow and does not execute the Phase 5 evidence harness. Do not mark the evidence harness validated until a successful exact-head run executes the focused runner.


## Current Phase 4/5 integration evidence checkpoint

- Chat 01 web bridge producer PR #83 head: `b751c2fe77377dd5b41d48a871f8b058fca73dde`; producer reports exact-head CI run `49566221497` success (browser acceptance/accessibility, GLB viewer acceptance across Chromium/Firefox/WebKit and mobile emulation, build).
- Chat 04 advanced voice producer PR #84 code head: `3ac3acac21410867daa53bab9c0e9212bac08f3f`; exact-head run `49566916862` success. Final documentation head `16819468d376bb3d35f5bf392d7b0f7d69c8b019` run `49567560093` completed SUCCESS (backend and frontend jobs).
- WS-07 voice composition test PR #90 head: `a8025c018bb1212125595609dabbbebb81381109`; exact-head workflow run `49571378628` completed SUCCESS (frontend-build and backend-tests both green).
- WS-07 Phase 4 composition PR #85 and Phase 5 harness PR #86 are blocked by the Chat 00 job-level `hashFiles()` conditional in the shared workflow; runs `49567548613`, `49567480879`, `49567731073` failed before jobs were created. Finding is reported on Chat 00 PR #75 comment `7738957221`; WS-07 did not edit Chat 00 workflow code.


## Master Integration Phase 1 checkpoint — 2026-12-15 (supersedes earlier CI checkpoint)

The unsupported job-level `hashFiles()` condition has been removed from the WS-07 descendant workflow branches. The focused job now starts, but the real-composition suite is exposing unresolved application/governance defects rather than passing:

- PR #94 candidate head `66121072febb726cb37a43ef916a34f7f7e43f00`, push run `49584366426`: `landing-integration` failed. The suite reports that `/api/v1/landing/session` is absent from the composed FastAPI route table. Diagnostic assertions confirm the test's `app` is the same object as `composition_root.app`, the imported Landing router is the same object as `composition_root.landing_intelligence_router`, and the router itself contains nine routes; nevertheless, no Landing route is present in `app.router.routes`. This requires Chat 00 composition-owner investigation. PR #94 adds diagnostics only; it does not bypass the gate.
- The same run's frontend job failed during the Chromium installation step; browser acceptance and build were skipped. This is an environment/setup failure, not a browser-test pass or confirmed product regression.
- PR #85 head `5dd99fe4ac0d1a41bfeea50f7c97a508baaf5e0d`, run `49583072586`: frontend-build passed; backend-tests reported 5 failures (three invalid/unavailable agent descriptor errors, one recovery-count mismatch, and the router-registration governance test); landing-integration failed on the missing mounted Landing route.
- PR #75 lineage backend run `49582138405`: 3 failures, 455 passed and 4 skipped. The failures are `KeyError: 'user:current'` in the WS-03 gateway evidence-context construction. This is WS-03-owned code and must be fixed by its owner.
- PR #85 backend tests include `test_landing_router_is_not_registered_until_central_composition_approval`, which conflicts with PR #75's router-mount intent and WS-07's real-composition expectation. The conflict has been reported on PR #75 (comment `7741349903`) and PR #85 (comment `7741350912`). The approval boundary must be clarified; do not weaken the governance test or claim composition acceptance without owner agreement.

The current CI evidence does **not** validate the Phase 4 composition suite or establish Phase 5 release readiness. Earlier run IDs and the previous `hashFiles()`-only blocker statement above are historical; use this checkpoint for the current disposition. PRs remain draft/open/unmerged. No approvals, merges, deployments or release decisions have been made.

- PR #94's full run `49584366426` subsequently completed with all three jobs failed: Landing integration failed on the same absent mounted route; backend-tests completed with 5 failures, 393 passed and 4 skipped (the same three agent-descriptor failures, recovery-count mismatch and router-registration governance conflict); frontend-build failed at Chromium installation, so browser acceptance and the production build were skipped. No product-browser acceptance result is claimed.
