# Chat 06 — Phase 0 Identity, Authentication and Workspace Audit

**Status:** Audit documented; implementation not started  
**Audit baseline:** `main` at `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5`  
**Audit branch:** `docs/chat06-phase0-identity-audit`  
**Scope:** Existing identity, authentication, workspace provisioning, tenant isolation, security tests, relevant open PRs and CI evidence.

## Executive summary

Companion OS already has a principal registry, signed principal tokens, a protected master provisioning path, logout revocation, principal-aware ORM scoping, ownership foreign keys, route-authentication regression tests and a personal-workspace bootstrap function. These components are the foundation to retain.

The current `main` public auth UI is not a usable public registration flow: its signup mode asks the browser user for the master provisioning credential and submits it to `POST /api/v1/auth/principals`. That endpoint is correctly master-key protected on the backend, but the credential must never be part of public onboarding. `main` also has no guest-trial lifecycle, guest quotas, guest conversion, email/password registration, email verification or account recovery in the inspected auth routes.

There are significant existing auth implementations in open draft PRs. They must be reconciled and reviewed before any new identity system is created. This audit does not treat open PR code as merged or production accepted.

## Repository evidence

| Area | Evidence | Audit finding |
|---|---|---|
| Identity registry | `backend/app/models.py`, migration `0004_user_identity_registry.py` | Existing `UserIdentity`; retain it |
| Principal provisioning | `backend/app/auth_routes.py` | Master credential required |
| Principal tokens | `backend/app/security.py` | Signed HS256-style custom token, issuer/audience/time checks, token version and expiry |
| Session identity | `GET /api/v1/auth/me` | Existing non-secret identity response |
| Logout | `POST /api/v1/auth/logout` | Increments principal token version; revokes all older tokens |
| Token rotation | `POST /api/v1/auth/tokens/rotate` | Master-credential-only rotation |
| Frontend gate | `frontend/src/AuthGate.tsx` | Signup currently asks for master key; bearer stored in localStorage |
| Workspace bootstrap | `backend/app/bootstrap.py` | `seed_personal_workspace` provisions a private workspace resource |
| ORM tenant scope | `backend/app/db.py` | Principal-aware loader criteria and flush ownership checks |
| Ownership constraints | `0010_owner_identity_foreign_keys.py` and later migrations | Foreign keys for listed owned tables |
| Auth route coverage | `backend/tests/test_stage2_authentication.py` | Test asserts all versioned API routes have an explicit principal auth dependency except enumerated credential/signature callbacks |
| Security operations | `backend/app/security_ops.py` | Authenticated audit and readiness endpoints |
| Guest trial | Inspected main auth, model, migration, frontend and branch inventory | No guest-specific lifecycle found; full-repository search remains a later verification gate |

## Confirmed critical findings

### C06-01 — Public signup is coupled to master provisioning

The current `AuthGate.tsx` signup mode accepts a `masterKey` and sends it as the bearer credential to `POST /api/v1/auth/principals`. The endpoint compares the supplied credential against configured `API_TOKEN`.

**Required direction:** keep this endpoint administrative. Public signup must use a separate, rate-limited public identity flow that creates a normal `UserIdentity` and issues a principal token using the existing token issuer. The master API token must never be sent to the browser or requested from a registrant.

### C06-02 — Main has no guest-trial security context

No guest principal model, guest session token, trial expiry, quota ledger, backend guest route policy, or guest-to-user conversion flow was found in the inspected main tree.

**Required direction:** guest identity must be a separate security context, not a special browser-only flag and not an unrestricted ordinary user. Guest quota enforcement must be backend-side and atomic across workers.

### C06-03 — Main has no public credential lifecycle

The inspected `main` auth router contains provisioning, current identity, logout and master token rotation only. It does not provide public password registration/login, email verification or user-initiated password recovery.

Open PRs contain candidate password and recovery implementations; see `AUTH_IMPLEMENTATIONS_AND_PR_REVIEW.md`.

### C06-04 — Browser bearer token is stored in localStorage

`AuthGate.tsx` persists the principal bearer token in `localStorage`. This is exposed to any successful same-origin script execution. The current implementation should be treated as an XSS-sensitive bearer-token design.

**Required direction:** evaluate a secure HttpOnly, Secure, SameSite cookie-backed session or a documented short-lived access-token plus protected refresh mechanism. Any cookie design must include CSRF controls and origin validation. Do not change storage until the API/frontend contract is approved in the final integration gate.

## Existing controls worth retaining

- Distinct `API_TOKEN` and `PRINCIPAL_TOKEN_SECRET` are required for production.
- Production startup fails closed for weak secrets, wildcard/insecure CORS, SQLite, missing PostgreSQL TLS, unsafe hosts and unbounded operational settings.
- Principal tokens validate signature, issuer, audience, subject, time claims and token version.
- Inactive identities are rejected.
- Logout increments `token_version`.
- ORM queries are scoped to the active principal for classified owned models.
- New owned rows receive the active principal as owner; child Message and WorkflowStep inserts are checked against their parent owner.
- Shared catalogue resources are classified and made read-only to ordinary principal sessions.
- Ownership foreign keys are added by migration for the declared owned tables.
- The stage-2 authentication tests include cross-principal tenant checks, route-boundary enumeration, nested child ownership and OAuth initiating-principal checks.
- Production shared rate limiting uses database-backed counters; the process-local sliding-window limiter is not a production multi-worker substitute.

## Audit limitations

This is a source and repository-state audit, not a penetration test. No local checkout/runtime execution was available in this audit session. GitHub Actions evidence is reported only for the exact commit/event observed. The ORM session hooks do not protect arbitrary SQL text or Core statements that bypass ORM loader criteria; those call sites require a dedicated inventory and targeted tests. The route-boundary test verifies dependency presence, not correctness of every route's resource-level authorisation.

## Phase 0 disposition

**Audit documentation is complete for the inspected evidence.** The implementation backlog and unresolved verification gates are recorded in the companion audit documents. No production auth, guest or workspace code was changed in Phase 0.
