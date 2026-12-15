# Chat 06 — Phase 1 Identity, Guest and Workspace Architecture

**Status:** Architecture baseline drafted; no runtime code or schema changed.  
**Base:** Phase 0 audit branch `docs/chat06-phase0-identity-audit`.  
**Implementation branch:** `feat/chat06-phase1-identity-architecture`.

## 1. Purpose and scope

Define the canonical identity, authentication, guest-trial, workspace and conversion architecture before implementation. Preserve the existing principal registry, principal-token verifier/issuer, principal-aware SQLAlchemy session, personal-workspace bootstrap and owner-scoped domain model. Do not introduce a second registered-user identity system.

Phase 1 is architecture/contracts only. Runtime SQL/Core inventory, route-level authorization tests and production security assessment remain separate verification gates; this document does not claim those audits are complete.

## 2. Canonical concepts and trust boundaries

| Concept | Canonical representation | Security meaning |
|---|---|---|
| Registered account | Existing `UserIdentity` | Durable registered principal; stable internal ID |
| Registered session | Existing principal token/session mechanism, hardened per contract | Authenticated principal authority; token version revocation |
| Guest trial identity | New, separate `GuestIdentity` record (proposed) | Anonymous, expiring, restricted trial subject; never a `UserIdentity` |
| Guest session | New opaque high-entropy bearer secret; only its hash persisted | Temporary proof of possession of one guest identity |
| Workspace | Existing workspace `Resource` plus explicit workspace identifier | Personal data container owned by a registered principal; not an identity |
| Guest trial container | Guest-scoped trial record/container | Temporary data container; not a registered workspace and not a principal |
| Capability grant | Server-side policy decision from capability registry | Operation permission; not inferred from UI visibility |

**Invariant:** identity, session and workspace identifiers are different types of authority. A workspace ID never authenticates a caller. A guest ID never satisfies a registered-principal dependency. A principal token never authorizes access to a guest record absent an explicit conversion transaction.

## 3. Registered principal architecture

- Retain `UserIdentity` as the sole canonical registered principal registry.
- Retain existing `issue_principal_token` and `verify_principal_token` as the canonical registered-principal token path; no parallel principal token issuer.
- Keep `POST /api/v1/auth/principals` administrative and master-credential protected. It is not public signup.
- Public registration must create an ordinary `UserIdentity` only after the public registration workflow's abuse controls and verification policy succeed.
- Principal tokens remain bound to `sub`, `ver`, `iat`, `nbf`, `exp`, `iss`, and `aud`; active identity and token version are checked on requests.
- Logout/recovery/security events that revoke sessions increment the principal's token version or use a separately designed session registry only if rotation semantics are explicitly adopted.
- Account credentials, verified contact channels and recovery factors belong in dedicated credential/verification records, not generic `Resource.payload`.

## 4. Guest identity and session architecture

Proposed separate persistence entities (names are logical contracts; physical schema is Phase 2):

- `GuestIdentity`: opaque server-generated ID, status, created/expiry timestamps, retention deadline, policy version and minimal abuse metadata.
- `GuestSession`: guest ID, cryptographic token hash, created/expiry/revoked timestamps, last-used timestamp and session generation. Raw session secret is returned once and never stored.
- `GuestQuota` / `GuestUsageEvent`: server-side quota policy and atomic consumption ledger with idempotency keys.
- `GuestTrialData`: guest-owned allowlisted trial records, with strict guest ownership and expiry. It must not be represented as ordinary principal-owned rows by forging `owner_id`.

Guest session credential is a cryptographically random opaque secret (minimum 256 bits of entropy). Store a keyed hash or cryptographic hash suitable for high-entropy tokens; compare in constant time. Do not place it in URLs, analytics, logs, error messages or local persistent storage. Rotate/revoke it on conversion and suspicious activity. Guest session expiry and identity expiry are server-enforced on every request.

Guest authorization is a separate dependency and policy context (e.g. `require_guest_access`), not a special case inside `require_local_access`. It resolves a guest identity and attaches a distinct `guest_id` to request/session context. It must never set `principal_id` to the guest ID.

## 5. Workspace and data ownership

- Continue to use the existing `UserIdentity.id` as the registered owner key where current domain models require it.
- Continue to provision a personal workspace through `seed_personal_workspace`; workspace resource ID is distinct from owner principal ID.
- Do not equate a workspace with an account, a session, or a guest trial.
- Guest data lives in a guest-specific ownership namespace and dedicated guest storage/records. No guest identity is inserted into principal foreign keys.
- Conversion is the only permitted bridge between guest-owned and principal-owned data. The server verifies ownership and allowlists every transferable record type.
- Collaboration/multiple workspace membership is out of scope unless a later architecture decision explicitly adds membership roles and authorization checks.

## 6. Authorization model

Deny by default. Every route declares one of: public, registered-principal, guest, administrative/master, signed-provider-callback. A route must not accept a guest session as a principal token or vice versa.

For each guest operation, authorization is the intersection of:
1. valid, unexpired, non-revoked guest session;
2. guest identity active and within retention window;
3. endpoint explicitly marked guest-eligible;
4. capability registry allowlist permits the operation;
5. quota is atomically available;
6. requested record belongs to the resolved guest identity.

For registered operations, retain existing principal dependency and owner scoping; add route-specific resource/workspace membership checks where needed. Frontend gating is UX only and is never an authorization control.

## 7. Quotas and abuse controls

Quota policy is centrally configured and versioned, not scattered across routes. Candidate dimensions: trial duration, total interactions, AI request/token budget, voice duration/concurrency, upload/storage, conversation count, capability class, and request rate. Product values remain configurable and are not invented in Phase 1.

Consumption must be atomic across concurrent requests and multiple application workers. Use database transactions/conditional updates or another shared atomic store; never process-local counters as the authoritative quota. An idempotency key prevents retries from double-charging. Quota check and consumption occur before expensive side effects, in the same transaction where feasible. If quota storage is unavailable, guest operations fail closed.

## 8. Guest-to-account conversion

Conversion protocol is specified in `PHASE_1_AUTH_API_CONTRACTS.md`. Core invariants:

- User separately completes registered-account authentication.
- Guest proof is supplied only in an authorization header/cookie, never URL query.
- Server creates a one-time conversion challenge bound to both guest and authenticated principal, with a short expiry.
- Confirmation consumes the challenge atomically and is idempotent.
- Transfer is allowlisted, ownership-verified and transactional.
- No arbitrary guest-selected owner IDs, workspace IDs or record types are accepted.
- On success, guest session is revoked/rotated and conversion is auditable without secrets.
- On failure, either no transfer occurs or the transaction is safely resumable using a durable idempotency record.

## 9. Cross-workstream contracts

| Workstream | Contract boundary |
|---|---|
| Chat 00 — architecture | Final API/event/schema contract approval deferred to final approval gate as requested; this Phase 1 draft is the proposed baseline |
| Chat 02 — frontend | Public onboarding, guest-session lifecycle, guest/registered state distinction, no master credential collection; browser token transport aligned with security decision |
| Chat 03 — intelligence | Explicit principal-vs-guest context; guest prompts/memory/retrieval cannot access registered memory; guest data not silently promoted |
| Chat 04 — voice | Guest voice session requires guest identity + guest capability grant + quota; voice session cannot inherit principal permissions |
| Chat 05 — capability registry | Deny-by-default guest capability allowlist and per-operation policy evaluation; no client-supplied role/permission |
| Chat 06 — identity | Owns principal/guest authentication, registration/recovery, guest lifecycle, conversion and identity/workspace ownership contracts |

No other workstream should implement a guest identity issuer, registered principal issuer, guest quota ledger or conversion protocol independently.

## 10. Security and privacy requirements

- Separate secrets: master provisioning credential, principal-token signing secret, email/verification secrets, guest session tokens and conversion challenges.
- No secret is returned from persistence or logged; credentials never enter generic resource payloads.
- Public endpoints are rate-limited using shared production storage and generic responses where account enumeration is possible.
- Verification/recovery tokens are random, hashed at rest, single-use, short-lived and purpose-bound.
- Passwords (if password auth is retained) use a modern memory-hard password hash with parameters selected and benchmarked for deployment; plaintext is never persisted.
- Browser session transport decision must address XSS and CSRF. Prefer HttpOnly/Secure/SameSite cookies with CSRF/origin defenses or a formally threat-modeled short-lived access token approach. No storage migration is performed in Phase 1.
- Minimize guest abuse metadata; define retention/deletion and provide a deterministic cleanup path.
- Audit events record actor type, action, outcome, policy version and correlation ID, never bearer tokens, passwords, raw verification tokens or sensitive content.

## 11. Migration and rollout strategy

1. Add guest tables and indexes through Alembic; do not repurpose `UserIdentity` or existing principal foreign keys.
2. Deploy schema before enabling guest endpoints.
3. Introduce guest dependency and route policy behind a disabled feature flag.
4. Enable guest-eligible low-risk routes only after route-level ownership and quota tests pass.
5. Keep public signup separate from master provisioning; do not expose admin provisioning route to browser.
6. Add conversion only after guest data ownership and idempotency are tested.
7. Enable progressively with monitoring, rollback flag and expiry cleanup.
8. Never migrate existing principal records or personal workspace ownership as a side effect of enabling guest trials.

## 12. Explicit non-goals

- No generic multi-tenant SaaS or workspace collaboration.
- No guest access to registered-user memories, billing, integrations, secrets, settings or security operations.
- No automatic conversion or silent data transfer.
- No master credential in public browser onboarding.
- No new principal registry or parallel principal token format.
- No quota values asserted without product decision.
- No approval/sign-off request during Phase 1; final approvals occur after all phases and evidence.

## 13. Phase 1 completion criteria

- [x] Canonical principal identity and reuse boundary defined.
- [x] Guest identity/session separated from registered principal.
- [x] Workspace ownership distinguished from identity/session.
- [x] Route trust classes and deny-by-default authorization model defined.
- [x] Guest quota/atomicity contract defined.
- [x] Guest conversion invariants and transaction boundary defined.
- [x] Cross-workstream ownership and interfaces recorded.
- [x] Security/privacy/migration/rollout requirements recorded.
- [x] No implementation ownership duplication introduced.
- [ ] Final Chat 00/workstream approval — deliberately deferred to final project approval.
- [ ] Implementation and runtime security evidence — subsequent phases, not Phase 1.

**Phase 1 result:** Architecture baseline and contracts drafted. No runtime implementation, schema migration, or security acceptance is claimed by this document.
