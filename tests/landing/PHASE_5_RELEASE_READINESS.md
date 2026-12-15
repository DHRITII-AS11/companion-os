# WS-07 Phase 5 — Release Readiness Evidence Harness

**Status: EVIDENCE FRAMEWORK IMPLEMENTED; product release readiness is not established.**  
**Scope:** WS-07 test-owned paths only.  
**Purpose:** Make hardening and release-readiness claims traceable to one exact candidate SHA, reproducible CI runs and explicit manual evidence.

## Implemented

- `release_evidence.schema.json`: versioned JSON Schema for a release-evidence manifest.
- `validate_release_evidence.py`: standard-library validator for exact commit identity, unique workflow runs/gates, HTTPS run references, evidence references, required gate inventory and candidate-SHA binding.
- `release_evidence.template.json`: intentionally blocked starter manifest; it is structurally valid but cannot pass `--require-ready`.
- `test_release_evidence.py`: negative/positive tests for malformed SHAs, duplicate gates, missing evidence, mismatched candidate evidence and missing exact-head CI.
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
