# Chat 06 — Phase 4 Public Registration and Authentication

**Status:** Implementation committed; exact-head CI and runtime acceptance pending.  
**Branch:** `feat/chat06-phase4-public-auth`  
**Base:** `feat/chat06-phase3-guest-data-isolation`

## Scope

Phase 4 adds public email/password registration, email verification, password login and password recovery while retaining `UserIdentity` as the only registered-principal registry. This is backend/API scope; frontend auth UX and guest-to-account conversion are subsequent phases.

The Phase 0 proposal placed public registration in Phase 3, but executed Phase 3 delivered guest-data isolation. The execution sequence is reconciled here: Phase 4 public authentication, Phase 5 guest-to-principal conversion and onboarding integration, Phase 6 cross-workstream security/release verification.

## Implemented

- Added `PrincipalCredential` keyed by canonical `UserIdentity.id`; email and scrypt password hash are stored outside generic resource payloads.
- Added one-time `EmailActionToken` records. Only SHA-256 token digests are persisted; raw tokens are returned only in development/test and sent by configured SMTP in staging/production.
- Added public `POST /api/v1/auth/register`, `/verification/resend`, `/verify-email`, `/login`, `/password-recovery/request` and `/password-recovery/confirm`.
- Registration creates an unverified credential attached to the canonical principal. Login is blocked until email verification succeeds.
- Verification bootstraps the same owner-scoped personal workspace and Academy records used by administrative provisioning.
- Password reset increments canonical `UserIdentity.token_version`, invalidating all previously issued principal tokens; action tokens are one-time and expire after 30 minutes.
- Existing master-key-protected `POST /principals` and `/tokens/rotate` remain administrative only; public routes do not accept the master key.
- Shared database-backed rate limits protect registration, verification resend, login and recovery.
- Login uses the existing `issue_principal_token`; no second principal-token issuer was introduced.

## API

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/v1/auth/register` | Create canonical principal and issue verification code |
| POST | `/api/v1/auth/verification/resend` | Resend verification code without account enumeration |
| POST | `/api/v1/auth/verify-email` | Consume one-time email verification code |
| POST | `/api/v1/auth/login` | Authenticate verified account by handle or email |
| POST | `/api/v1/auth/password-recovery/request` | Request reset without account enumeration |
| POST | `/api/v1/auth/password-recovery/confirm` | Set new password and revoke prior sessions |

## Configuration

Staging/production must set `SMTP_HOST`, `SMTP_FROM_EMAIL`, `SMTP_PORT`, and valid TLS-capable SMTP credentials where required. SMTP uses implicit TLS when `SMTP_USE_SSL=true`; otherwise STARTTLS is required. Development/test returns one-time codes in API responses for local verification only. Production never returns raw action tokens.

## Security properties and limits

- Passwords use scrypt (N=16384, r=8, p=1, 256-bit output and per-password random salt).
- Passwords, SMTP secrets and raw action tokens are never written to resource payloads.
- Email addresses are normalized to lowercase; unique constraints handle concurrent registration races.
- Unknown-user login performs a dummy scrypt verification and returns the same generic credential error.
- Verification and reset tokens are random, hash-at-rest, purpose-bound, one-time and time-limited.
- Password reset invalidates all principal bearer tokens through the canonical token-version mechanism.
- Database-backed rate limits use direct peer IP; reverse-proxy deployments must configure trusted proxy handling before relying on client-IP limits.
- Email delivery failures are logged without credentials or tokens; verification can be resent.
- MFA, passkeys, breached-password screening, frontend auth UX and external penetration testing are outside this phase.

## Acceptance checklist

- [x] Canonical identity registry reused; no duplicate user table or token issuer.
- [x] Public registration separated from master provisioning.
- [x] Email verification gates password login.
- [x] Password reset revokes existing principal sessions.
- [x] Shared database-backed rate limits and generic recovery response.
- [x] Migration `0014_public_principal_credentials`.
- [x] Backend tests for registration, verification, login, reset, replay and enumeration response.
- [ ] Exact-head backend tests and SQLite migration suite.
- [ ] PostgreSQL migration integration.
- [ ] Frontend integration and browser acceptance — Phase 5.
- [ ] Final security review/approvals — deferred until all implementation phases are complete.
