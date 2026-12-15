# Chat 06 — Phase 1 Authentication and Guest API Contracts

**Status:** Proposed API contract; implementation deferred to subsequent phases.  
**Compatibility:** Existing `/api/v1/auth/principals`, `/me`, `/logout`, and `/tokens/rotate` remain in place with their existing administrative/principal semantics.

## 1. Route trust classes

Every endpoint must be declared exactly one trust class:

- `PUBLIC`: no identity; strict shared rate limit and input validation.
- `GUEST`: valid guest session; guest policy and quota checks required.
- `PRINCIPAL`: valid registered principal token/session; principal owner scoping required.
- `MASTER`: administrative provisioning credential only; never exposed to public browser.
- `PROVIDER_CALLBACK`: signed, expiring, one-time provider proof; no browser principal assumption.

No endpoint silently downgrades from principal to guest or accepts either token interchangeably.

## 2. Existing registered auth routes

| Method/path | Trust | Contract |
|---|---|---|
| POST `/api/v1/auth/principals` | MASTER | Existing administrative principal provisioning only |
| GET `/api/v1/auth/me` | PRINCIPAL | Existing authenticated principal profile |
| POST `/api/v1/auth/logout` | PRINCIPAL | Existing token-version revocation |
| POST `/api/v1/auth/tokens/rotate` | MASTER | Existing master-authorized token rotation |

## 3. Proposed public account routes

These routes are contracts only; exact request fields are subject to schema and privacy review during implementation.

| Method/path | Trust | Behavior |
|---|---|---|
| POST `/api/v1/auth/register` | PUBLIC | Create pending registration, apply abuse controls, issue one-time verification challenge; do not issue full privileges before verification |
| POST `/api/v1/auth/verify-email` | PUBLIC | Consume purpose-bound, hashed, single-use verification token; activate verified contact channel |
| POST `/api/v1/auth/login` | PUBLIC | Authenticate account credential; generic failure response; issue principal session |
| POST `/api/v1/auth/password/forgot` | PUBLIC | Always return generic accepted response; issue rate-limited recovery challenge if eligible |
| POST `/api/v1/auth/password/reset` | PUBLIC | Consume single-use reset challenge, update credential, revoke prior sessions |
| POST `/api/v1/auth/sessions/revoke-all` | PRINCIPAL | Revoke all active principal sessions using canonical revocation semantics |
| GET `/api/v1/auth/me` | PRINCIPAL | Existing contract retained |

Registration must not accept or return the master API credential. Account uniqueness conflicts must not leak whether an address exists through distinguishable timing or response text. Verification tokens are never logged or stored in plaintext.

## 4. Proposed guest routes

| Method/path | Trust | Behavior |
|---|---|---|
| POST `/api/v1/guest-trials` | PUBLIC | Create guest identity/session subject to abuse policy; return opaque guest session secret once |
| GET `/api/v1/guest-trials/me` | GUEST | Return non-secret guest status, expiry, quota summary and policy version |
| POST `/api/v1/guest-trials/usage` | GUEST | Internal/server-authorized quota consumption contract; clients cannot submit authoritative usage counts |
| POST `/api/v1/guest-trials/conversions` | GUEST + PRINCIPAL | Start conversion challenge only when both contexts are independently authenticated |
| POST `/api/v1/guest-trials/conversions/{conversion_id}/confirm` | GUEST + PRINCIPAL | Atomically confirm one-time conversion and allowlisted data transfer |
| DELETE `/api/v1/guest-trials/me` | GUEST | Revoke guest session and request deletion subject to retention/audit rules |

The usage route is not a client-controlled increment endpoint. Actual quota consumption must be invoked by trusted server services at the point an operation is admitted/executed.

## 5. Guest session transport

- The raw guest secret is returned once by `POST /guest-trials`.
- Subsequent requests use a dedicated guest authorization scheme or a secure HttpOnly cookie; exact transport is selected during implementation after CSRF/XSS threat modeling.
- Guest secret is never accepted in query strings, path segments, generic JSON payloads or analytics events.
- Store only a cryptographic hash of the high-entropy secret; do not store the raw token.
- Guest session must be revocable, expiring and rotatable.
- Principal and guest credentials must be parsed by separate dependencies and cannot be substituted.

## 6. Conversion protocol

1. Client proves guest session in guest context and registered principal in principal context.
2. Server creates a short-lived conversion record containing random challenge hash, guest ID, principal ID, expiry, status and idempotency key.
3. Client confirms using the conversion ID and one-time challenge proof; server revalidates both contexts.
4. In one transaction, server locks the conversion record, validates pending status/expiry, checks each candidate record's guest ownership and type allowlist, transfers ownership, marks conversion complete and revokes guest session.
5. Repeated confirmation returns the prior non-secret result or a deterministic conflict; it never transfers records twice.
6. Any failed precondition transfers nothing. Side effects outside the DB transaction use an outbox/idempotent worker.

No caller-supplied `owner_id`, `principal_id`, workspace ID or arbitrary table/record type is trusted.

## 7. Error and response behavior

- Authentication failures use generic 401/403 responses without revealing whether an account exists.
- Registration and password recovery use enumeration-resistant response semantics.
- Quota exhaustion returns a stable machine-readable error code and non-sensitive remaining/limit summary where appropriate.
- Expired/revoked guest sessions are rejected consistently.
- Conversion conflicts are deterministic and idempotent.
- Never include token, password, challenge, verification code or sensitive identity data in error details.

## 8. Versioning and compatibility

- All new routes remain under `/api/v1` until an explicit API versioning decision.
- Existing principal token claim contract is unchanged.
- Guest credential is a separate opaque credential; no `guest` boolean claim is added to principal tokens.
- New DB entities and indexes are introduced with Alembic in a later phase.
- API schemas must be typed, bounded and reject unexpected authority-bearing fields.
