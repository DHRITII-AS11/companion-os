# Chat 06 — Phase 1 Identity and Guest Trial Threat Model

**Status:** Design threat model, not a penetration-test report.

## Assets

- Registered principal credentials and active sessions.
- Guest session secrets, guest identities and trial data.
- Workspace records and principal-owned resources.
- Password-verification and recovery challenges.
- Guest quota balances and usage ledger.
- Conversion challenges and transfer records.
- Master provisioning credential and principal signing secret.
- Security audit metadata and privacy/retention state.

## Trust boundaries

1. Browser/device to public API.
2. Browser/device to guest-session API.
3. Public registration/recovery endpoints to credential store and outbound verification adapter.
4. Guest request context to guest data store and capability policy.
5. Principal request context to principal-owned resources and workspace.
6. Guest-to-principal conversion transaction.
7. API workers to shared quota/session persistence.
8. Runtime to logs, analytics and operational telemetry.
9. Chat 03 intelligence, Chat 04 voice and Chat 05 capability enforcement boundaries.

## Threats and required mitigations

| Threat | Attack path | Required mitigation / acceptance evidence |
|---|---|---|
| Master key disclosure | Public signup requests master credential | Separate public registration; browser never receives master key; negative API/UI test |
| Guest token theft | XSS, logs, URL, browser persistence | High entropy opaque token, hash at rest, no URL/logging, secure transport, rotation/revocation |
| Guest/principal confusion | Guest ID passed as principal subject | Separate dependencies, credential parsers and DB ownership namespace; cross-context rejection tests |
| IDOR / tenant escape | Caller changes record/workspace ID | Server-resolved owner scope, route-level object authorization and nested-child tests |
| Guest quota race | Parallel requests exceed budget | Atomic conditional consumption and concurrent multi-worker tests |
| Replay | Reuse conversion/verification/reset token | Single-use hashed challenge, expiry, row lock/unique constraint, replay tests |
| Conversion theft | Attacker pairs another guest session with account | Both contexts independently authenticated, one-time challenge binding, CSRF/origin checks |
| Partial transfer | Crash midway through data ownership changes | DB transaction, idempotency record, outbox for external side effects, fault-injection tests |
| Account enumeration | Different registration/recovery responses | Generic responses, shared rate limits and timing-aware tests |
| Credential stuffing | Repeated login attempts | Shared rate limits, progressive abuse controls, monitoring and credential hashing |
| Password database compromise | Offline cracking | Memory-hard password hashing, parameter review and no plaintext persistence |
| Session fixation | Reuse guest/session ID after auth transition | Rotate session on auth/conversion and invalidate previous token versions |
| CSRF | Cookie-backed session requests forged cross-site | SameSite, CSRF token/origin validation and browser integration tests |
| XSS token exfiltration | Script reads localStorage bearer | Prefer HttpOnly cookie; CSP/output encoding; if bearer storage retained, explicit threat acceptance |
| Guest data over-retention | Expired guest data remains indefinitely | Explicit retention deadline, indexed cleanup, deletion tests and operational metrics |
| Logging sensitive data | Token/password/challenge in logs | Structured redaction, negative log-capture tests and no raw payload logging |
| Capability escalation | Guest invokes unapproved AI/voice/tool capability | Server-side deny-by-default registry gate and negative tests per capability |
| Runtime SQL bypass | Raw SQL omits principal/guest filters | Exhaustive SQL/Core inventory, explicit tenant predicates, DB-level constraints and adversarial tests |
| Abuse metadata overcollection | Device/IP fingerprint retained indefinitely | Purpose limitation, minimization, retention and access restrictions |

## Security invariants

1. A guest credential never authenticates a registered principal.
2. A principal credential never authenticates a guest identity.
3. No client input determines its authoritative owner ID.
4. A workspace ID conveys no authentication or authorization by itself.
5. Guest access is deny-by-default and cannot reach registered memories, integrations, billing, secrets or security operations.
6. Quota decisions are server-side, atomic and shared across workers.
7. Verification, recovery and conversion challenges are purpose-bound, short-lived, hashed and single-use.
8. Data transfer occurs only after explicit user consent and ownership verification.
9. Every authorization failure and conversion event is auditable without secrets.
10. Fail closed when shared session/quota state is unavailable.
