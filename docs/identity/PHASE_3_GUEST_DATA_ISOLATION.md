# Chat 06 — Phase 3 Guest Data Isolation

**Status:** Implementation committed; exact-head CI and runtime acceptance pending.  
**Branch:** `feat/chat06-phase3-guest-data-isolation`  
**Base:** `feat/chat06-phase2-guest-session-foundation`

## Scope

Phase 3 establishes a small, explicit guest-owned data boundary on top of the Phase 2 guest identity/session/quota foundation. It does not create a second principal identity system, reuse principal-owned `Resource` rows, or implement AI memory, voice sessions, capability grants, account registration or guest-to-account conversion.

## Implemented

- Added `GuestTrialRecord` in a dedicated `guest_trial_records` table with a foreign key to `guest_trials`, cascade deletion, and guest/time index.
- Added Alembic migration `0013_guest_trial_data` after `0012_guest_trial_foundation`.
- Added a single allowlisted record type, `trial_note`; the database also enforces the type constraint.
- Added guest-authenticated create, list, read, update and delete routes under `/api/v1/guest-trials/data`.
- Every record query is scoped to the guest ID resolved by `require_guest_access`; caller-supplied guest or owner identifiers are not accepted.
- Payloads are JSON-serializable and limited to 8 KiB. Unexpected request fields and unapproved record types are rejected.
- Create and update consume the server-side guest interaction quota in the same database transaction as the data mutation. Quota exhaustion fails closed with HTTP 429.
- Guest record data is removed through the guest trial foreign-key cascade when the retained guest trial is purged.
- Corrected the quota exhaustion test to set its intended two-interaction policy explicitly rather than depending on the default quota of twenty.

## API

| Method | Path | Trust boundary | Behavior |
|---|---|---|---|
| POST | `/api/v1/guest-trials/data` | GUEST | Create an allowlisted trial note; consume one interaction |
| GET | `/api/v1/guest-trials/data` | GUEST | List only the current guest's records |
| GET | `/api/v1/guest-trials/data/{record_id}` | GUEST | Read only a record owned by the current guest |
| PUT | `/api/v1/guest-trials/data/{record_id}` | GUEST | Update only a record owned by the current guest; consume one interaction |
| DELETE | `/api/v1/guest-trials/data/{record_id}` | GUEST | Delete only a record owned by the current guest |

## Security properties

- Guest credentials continue to use the dedicated `Guest` authorization scheme.
- Principal bearer tokens are not accepted by these routes; guest tokens do not authorize principal routes.
- Guest records are not stored in principal-owned `Resource` tables and do not populate principal identity context.
- Cross-guest reads and writes are denied by query scoping; a foreign record ID returns 404.
- Quota consumption and writes share a transaction, so a failed data mutation does not charge a committed interaction.
- Data type and payload size are bounded at the API boundary; record type is constrained again in the database.
- Guest data is ephemeral and follows the guest trial retention/cascade lifecycle.

## Tests added or corrected

- Explicitly configured quota exhaustion test.
- Cross-guest list/read isolation.
- Guest-scoped CRUD behavior.
- Quota consumption and exhaustion on data writes.
- Invalid record type and oversized payload rejection.
- Existing guest/principal trust separation, expiry, revocation, token hashing and quota tests remain in place.

## Deliberate boundaries / follow-on work

- No guest AI, memory, voice, integrations, billing, workspace or general platform-resource access is enabled.
- Chat 03/04/05 remain owners of AI identity context, voice access and capability policy respectively. Those workstreams must call the identity/quota seam rather than create parallel guest authorization or quota ledgers.
- Only `trial_note` is enabled. Adding record types requires an explicit schema/API allowlist and ownership review.
- No guest-to-account transfer, public registration, email verification or recovery is implemented here.
- Trusted-proxy IP handling for guest creation remains a deployment prerequisite from Phase 2.
- Full route authorization correctness audit, exhaustive SQL/Core inventory, PostgreSQL migration integration, penetration testing and production security acceptance remain separate gates.

## Acceptance checklist

- [x] Dedicated guest-owned record table and FK cascade.
- [x] Alembic migration follows the Phase 2 guest foundation.
- [x] Guest-only data CRUD endpoints with per-record guest ownership scoping.
- [x] Allowlisted record type and bounded JSON payload.
- [x] Server-side quota charged atomically with writes.
- [x] Tests cover cross-guest isolation, CRUD, quota exhaustion and validation.
- [ ] Exact-head backend tests, SQLite migration suite and frontend build — pending.
- [ ] PostgreSQL migration integration — pending.
- [ ] Cross-workstream capability/AI/voice integration — subsequent integration work.
- [ ] Final approvals — deferred until all implementation phases and evidence are complete.

Phase 3 is not accepted until exact-head CI and migration evidence pass. No merge or approval is requested in this phase.
