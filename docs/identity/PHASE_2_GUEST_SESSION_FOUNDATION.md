# Chat 06 — Phase 2 Guest Session Foundation

**Status:** Implementation committed; CI and runtime acceptance pending.  
**Branch:** `feat/chat06-phase2-guest-session-foundation`  
**Base:** `feat/chat06-phase1-identity-architecture`

## Implemented

- Added a distinct `GuestTrial` persistence entity; guest IDs are not rows in `UserIdentity`.
- Added `GuestSession` persistence with SHA-256 digests of 256-bit-class random opaque session secrets; raw secrets are returned once and are not stored.
- Added a separate `GuestQuota` counter and atomic conditional update helper to prevent over-consumption under concurrent workers.
- Added Alembic migration `0012_guest_trial_foundation`.
- Added dedicated `Guest <token>` authentication dependency. It does not set principal identity or principal SQLAlchemy scope.
- Added public trial creation with shared database-backed IP rate limiting, guest self-status and guest revocation endpoints.
- Added production bounds for guest TTL, retention, interaction quota and creation rate limits.
- Added daily retention cleanup for expired guest sessions and guest records.
- Added guest lifecycle, credential separation, expiry, revocation and quota tests.
- Updated the route-boundary regression test to require the dedicated guest dependency on guest endpoints and explicitly classify only guest creation as public.

## Routes

| Method/path | Boundary |
|---|---|
| POST `/api/v1/guest-trials` | Public + shared rate limit |
| GET `/api/v1/guest-trials/me` | Dedicated guest session |
| DELETE `/api/v1/guest-trials/me` | Dedicated guest session |

Guest session requests use `Authorization: Guest <opaque-secret>`; principal bearer tokens are not accepted by guest endpoints, and guest tokens are not accepted by principal endpoints.

## Configuration defaults

| Setting | Default |
|---|---:|
| `GUEST_TRIAL_TTL_SECONDS` | 7,200 seconds |
| `GUEST_TRIAL_RETENTION_DAYS` | 7 days |
| `GUEST_TRIAL_INTERACTION_LIMIT` | 20 interactions |
| `GUEST_TRIAL_START_LIMIT` | 5 |
| `GUEST_TRIAL_START_WINDOW_SECONDS` | 3,600 seconds |

Production startup validates safe bounds. These are configurable implementation defaults, not product-final quota approvals.

## Security boundaries and limitations

- No guest data routes or guest capability grants are enabled yet.
- No guest-to-account conversion, public registration, email verification or password recovery is implemented in this phase.
- Guest quota consumption is exposed as a server-side service helper, not a client-controlled usage endpoint. Capability/runtime workstreams must invoke it before guest operations are admitted.
- The current abuse limiter keys trial creation using the direct ASGI client IP. Reverse-proxy deployments must configure trusted proxy handling before relying on forwarded client addresses.
- Session secret hashing relies on high-entropy random tokens; raw secrets are never logged or persisted.
- No claim is made that the full route-level authorization audit, exhaustive raw SQL/Core inventory, penetration testing or production security acceptance is complete.

## Phase 2 acceptance checklist

- [x] Guest identity is distinct from registered principal identity.
- [x] Guest session is a separate credential scheme and dependency.
- [x] Session token is high entropy, hashed at rest, expiring and revocable.
- [x] Guest trial creation is protected by shared rate limiting.
- [x] Guest quota is stored server-side and consumed atomically.
- [x] Guest expiry and retention timestamps are enforced.
- [x] Scheduled cleanup removes expired guest credentials and retained trial records.
- [x] Alembic migration and ORM metadata are included.
- [x] Dedicated tests cover separation, expiry, revocation, token hashing and quota exhaustion.
- [x] Existing route-authentication regression test recognizes explicit guest boundaries.
- [ ] Exact-head CI and test results — pending.
- [ ] Cross-workstream guest capability, AI and voice enforcement — subsequent integration phases.
- [ ] Final architecture/workstream approvals — deferred until final project approval.

Phase 2 does not enable guest access to Companion OS domain capabilities. It establishes the isolated guest identity/session/quota foundation for later phases.
