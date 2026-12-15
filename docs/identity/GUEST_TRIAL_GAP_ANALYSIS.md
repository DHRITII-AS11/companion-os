# Chat 06 — Guest Trial Gap Analysis

**Baseline:** `main` at `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5`  
**Status:** No guest trial implementation identified in inspected main sources.

## Required lifecycle

```text
Public landing
   |
   +--> Start guest trial
   |       |
   |       +--> backend issues guest identity + short-lived session
   |       +--> backend applies route/capability allowlist
   |       +--> backend enforces quotas and expiry
   |       +--> guest data remains isolated
   |       |
   |       +--> convert -> authenticated account -> explicit data transfer
   |
   +--> Register / sign in -> authenticated principal -> personal workspace
```

This is a target lifecycle, not an existing implementation.

## Required guest controls

| Control | Required behavior |
|---|---|
| Guest identity | Server-issued opaque ID, not a client-chosen user ID |
| Session | Cryptographically strong, expiring and revocable |
| Context separation | Guest ID is not a registered principal or workspace owner |
| Backend authorization | Every guest-accessible route explicitly checks guest session and policy |
| Quotas | Atomic backend counters, shared across workers/instances |
| Expiry | Server-side enforcement on every request and scheduled cleanup |
| Abuse prevention | IP/account/device-aware throttling with privacy minimization |
| Data access | Guest can access only guest-owned trial records and explicitly public catalogues |
| Capability policy | Deny-by-default allowlist coordinated with capability registry |
| AI context | Guest scope passed as a distinct context; no registered-user memory access |
| Voice | Guest voice permissions and quotas enforced server-side |
| Conversion | Session possession, account authentication, one-time nonce and replay protection |
| Transfer | Explicit user consent; allowlisted records only; atomic owner reassignment |
| Retention | Defined guest data expiry and deletion policy |
| Observability | No raw tokens, passwords, sensitive prompts or unnecessary personal data in logs |

## Quota dimensions to decide during architecture implementation

- Trial duration.
- Total interaction count.
- AI request/token budget.
- Voice minutes and concurrent voice sessions.
- Upload/storage limits.
- Number of guest conversations.
- Tool/capability allowlist.
- Rate limits per IP/session.
- Whether quota exhaustion blocks, resets or offers registration.

No quota values should be hard-coded before product and runtime contracts are established with Chat 00 and relevant workstreams.

## Conversion security invariants

1. Guest session secret is never accepted from a URL query parameter.
2. Conversion endpoint requires a valid, unexpired guest session.
3. The user must separately authenticate to a registered identity.
4. A one-time server nonce binds the conversion transaction to both contexts.
5. Conversion is atomic and idempotent; a replay cannot transfer data twice.
6. The server verifies guest data ownership before transfer.
7. Only approved record types are eligible for transfer.
8. The authenticated account must not inherit arbitrary guest-supplied owner IDs or permissions.
9. Conversion invalidates or rotates the guest session.
10. All transferred records receive the authenticated principal's ownership under server control.
11. Conversion events are auditable without logging secrets or sensitive payloads.
12. Failure leaves both identities in a consistent state.

## Missing implementation inventory

No guest-specific model, migration, auth endpoint, quota ledger, guest route policy, frontend guest-session flow or conversion test was found in the inspected main authentication/workspace sources. This should be reconfirmed against the final consolidated branch before implementation because other open branches may contain unmerged work.

## Phase 1 inputs

Phase 1 should define:
- Guest identity and credential format.
- Principal/session/workspace separation.
- Account identifier and verification channel.
- Guest route/capability policy contract.
- Quota ledger schema and atomicity strategy.
- Guest-to-user conversion protocol.
- Retention and deletion policy.
- Frontend and voice/AI integration boundaries.
