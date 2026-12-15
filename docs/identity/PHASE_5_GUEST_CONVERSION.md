# Chat 06 — Phase 5 Guest-to-Principal Conversion

**Status:** Implementation and exact-head CI verified; final cross-workstream acceptance remains deferred.  
**Branch:** `feat/chat06-phase5-guest-conversion`  
**Base:** `feat/chat06-phase4-public-auth`

## Scope and ownership

Phase 5 implements the backend guest-to-principal conversion protocol. The existing canonical `UserIdentity`, principal token verifier, guest session, guest quota and guest data models remain authoritative. No second principal registry, guest token issuer, quota ledger or workspace model is introduced.

The public onboarding UI remains owned by Chat 02. This phase exposes the dual-credential API contract and CORS headers required by that UI; it does not modify Chat 02 frontend files or duplicate its onboarding state machine.

## API contract

| Method | Path | Trust | Behavior |
|---|---|---|---|
| POST | `/api/v1/guest-trials/conversions` | Guest + principal | Creates a short-lived conversion challenge bound to the independently authenticated guest and principal; requires a client idempotency key |
| POST | `/api/v1/guest-trials/conversions/{conversion_id}/confirm` | Guest + principal | Atomically imports allowlisted guest notes, marks conversion complete and revokes the guest session |

Both contexts are required on both calls:
- `Authorization: Bearer <principal-token>` authenticates the registered principal.
- `X-Guest-Authorization: Guest <guest-token>` proves possession of the separate guest session.
- Guest credentials are never accepted as principal bearer credentials, and principal credentials are never interpreted as guest credentials.
- Challenge proof is returned once and only its SHA-256 digest is persisted.

## Transfer semantics

- The challenge is bound server-side to guest ID and principal ID. Neither identifier is accepted from request JSON.
- The challenge expires after 10 minutes and can be consumed once. The principal/idempotency-key pair is database-unique.
- Confirmation uses a conditional database update as the single-winner claim; data transfer and final conversion state share one transaction.
- Only `trial_note` records are eligible. Records are copied into a principal-owned `guest_trial_import` resource; no arbitrary table, resource type, workspace ID or owner ID is accepted.
- The existing `seed_personal_workspace` helper is reused. The guest trial is marked converted, its guest sessions are revoked, and source guest records are deleted in the same transfer transaction.
- A failed challenge check transfers nothing. A completed confirmation retry is deterministic only while the same guest and principal contexts remain valid; the guest session is revoked on success.

## Frontend integration boundary

Chat 02 should:
1. Keep the guest token in its guest-session transport and the principal token in the registered-session transport.
2. Send both credentials on conversion calls using the separate headers above.
3. Generate a fresh idempotency key per conversion attempt and retain the challenge only for its short confirmation window.
4. Clear guest session state after successful conversion and refresh the principal workspace state.
5. Never send guest/principal IDs as authority-bearing request fields.

## Verification checklist

- [x] Separate guest and principal credentials required.
- [x] Challenge bound to both authenticated identities.
- [x] Hashed one-time challenge persistence and expiry.
- [x] Idempotency uniqueness per principal.
- [x] Allowlisted guest-note transfer into principal ownership.
- [x] Atomic conversion state, source cleanup and guest-session revocation.
- [x] Existing personal workspace bootstrap reused.
- [x] Backend tests added for missing credentials, invalid proof, cross-principal attempts, idempotency and ownership.
- [x] Exact-head backend suite and SQLite migration suite — 350 passed, 4 skipped, 1 warning.
- [x] PostgreSQL migration integration suite — 5 passed.
- [x] Frontend build, UX contract checks, browser acceptance and accessibility checks.
- [x] Exact-head push and pull-request workflows passed on `d53416284a9d7b26df80a567cb6851337e1b2019` (runs `49567364260` and `49567378620`).
- [ ] Chat 02 UI integration and cross-workstream end-to-end acceptance.
- [ ] Final security review/approvals — deferred until all implementation phases are complete.

## Explicit limits

This phase does not promote guest memory, AI conversation history, voice recordings, integrations, billing, credentials, secrets, settings or arbitrary resources. Only the dedicated guest `trial_note` record type is transferable. Product-specific onboarding screens and final approval remain outside Chat 06 implementation ownership.
