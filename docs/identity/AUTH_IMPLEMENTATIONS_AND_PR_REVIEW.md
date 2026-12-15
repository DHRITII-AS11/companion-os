# Chat 06 — Existing Authentication Implementations and PR Review

**Baseline:** `main` at `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5`  
**Review date:** 2026-12-15  
**Purpose:** Prevent duplicate authentication systems and preserve existing work.

## Relevant open pull requests

| PR | Branch / head | State | Scope | Phase 0 conclusion |
|---|---|---|---|---|
| [#25](https://github.com/DHRITII-AS11/companion-os/pull/25) | `feat/stage-2-mainline-integration` / `6c5201aeb48dd34d08becfbaa5174810a9d25b11` | Open, draft | Companion ID/password, trusted devices, recovery, Android client, migrations/tests | Candidate implementation; not merged or accepted |
| [#26](https://github.com/DHRITII-AS11/companion-os/pull/26) | `fix/round-1-auth-recovery-hardening` / `39c477e2247b2631e680754253221abe2afa6e0b` | Open, draft | Recovery hardening, browser-bound handoff, one-time recovery code, strong biometric key checks | Candidate hardening; CI failure observed for inspected PR commit |
| [#15](https://github.com/DHRITII-AS11/companion-os/pull/15) | `feature/companion-id-phone-otp` / `67d56986cbe2627864164e73aae054c83cb802ba` | Open, draft | Earlier Companion ID / phone OTP recovery proposal | Overlapping historical implementation; reconcile, do not duplicate |

## PR #25 findings

Inspected changed files include:

- `backend/app/trusted_device_routes.py`
- `backend/app/models.py`
- `backend/migrations/versions/0012_trusted_device_recovery.py`
- `backend/tests/test_trusted_device_recovery.py`
- `frontend/src/AuthGate.tsx`
- Android native client and Keystore implementation
- CI workflow

The backend implementation introduces `/api/v1/identity/register` and `/api/v1/identity/login`, uses the existing `UserIdentity` table, and issues tokens through the existing `issue_principal_token`. It therefore extends rather than replaces the existing principal/token architecture.

Observed issues requiring resolution before acceptance:

1. Registration accepts phone number but sets `phone_verified=False`; phone number is not proof of identity.
2. Registration collects date of birth and stores a keyed digest. The purpose, necessity, consent, retention and legal basis must be documented; do not collect it by default without a justified product requirement.
3. Password length is constrained to 5–15 characters. This is an inadequate policy for a modern public account system and must be replaced with a safer length/strength policy and breached-password/rate-limit considerations.
4. The account flow returns emergency and recovery codes once. UX, safe display, storage guidance and recovery rotation need acceptance tests.
5. There is no email verification in the inspected PR registration implementation.
6. The account identity uses generated Companion IDs rather than verified email identity. This can be a product decision, but it does not satisfy email verification.
7. The Android README explicitly says physical-device QA is still required; CI compilation cannot prove hardware-backed key behavior or OEM lifecycle behavior.
8. The public registration endpoint needs explicit abuse controls, atomic provisioning and transactional rollback review across all side effects.

## PR #26 findings

PR #26 extends recovery controls with:

- Browser public-key-bound recovery handoff.
- Browser poll-secret proof of possession.
- Emergency recovery case support.
- One-time recovery code.
- Strong biometric-only CryptoObject signing.
- Hardware-backed Android Keystore enforcement.

The diff indicates a deliberate attempt to prevent replay and avoid sending raw reset authorization to the trusted Android device. These are useful controls to retain after verification.

**CI evidence:** GitHub Actions returned a completed `Daily OS backend CI` run with conclusion `failure` for inspected PR head commit `39c477e2247b2631e680754253221abe2afa6e0b`. This is a hard blocker; do not accept PR #26 or assume the failure is transient without inspecting the failed job logs and fixing the cause.

The PR changes the Playwright workflow invocation to set `VITE_AUTH_BYPASS=true`. This is a test-mode setting and must remain constrained to the test process; verify it cannot leak into production builds or runtime configuration.

## PR #15 findings

PR #15 is an earlier overlapping Companion ID / phone OTP recovery proposal. Its open draft status means it is not an accepted dependency. The current main branch and PR #25/26 already contain a more developed identity/recovery direction. Do not revive or merge overlapping auth implementations without a single consolidated design and migration plan.

## Reuse decision

- Retain `UserIdentity` as the canonical principal registry.
- Retain `issue_principal_token` / `verify_principal_token` as the existing principal-token mechanism unless a security review establishes a concrete reason to replace it.
- Retain `seed_personal_workspace` for personal workspace provisioning.
- Retain the trusted-device/recovery work only after its PRs are reconciled, CI passes and security tests are expanded.
- Do not add a second user table, second JWT/session issuer, or independent workspace ownership system.
- Keep master provisioning and token rotation administrative.

## Required reconciliation gates

1. Establish one canonical public account identifier and verification channel.
2. Decide whether Companion ID, email, or both are login identifiers.
3. Remove unnecessary personal data collection.
4. Strengthen password policy and verify hashing parameters under production load.
5. Add email verification only if an email provider and delivery/expiry/replay behavior are implemented end to end.
6. Verify recovery tokens are random, single-use, short-lived, purpose-bound and stored only as hashes or encrypted browser-bound handoffs as appropriate.
7. Verify all account creation side effects are atomic or compensating and idempotent.
8. Re-run CI on the final consolidated branch and perform physical Android acceptance if trusted-device pairing remains in scope.
