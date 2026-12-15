# Identity, Guest Access and Audit Contracts

**Contract version:** 1.0.0  
**Phase:** 2 — Shared Technical Contracts

## 1. Actor resolution

The backend resolves an actor from a credential and server-side session/principal state. Request bodies must never contain trusted `owner_id`, `principal_id`, `role`, `access_tier` or authorization decisions.

Actor kinds:
- `principal`: existing active Companion OS identity authenticated by the existing principal bearer token.
- `guest`: restricted anonymous landing session authenticated by a separate opaque guest credential.
- `system`: internal scheduled/system operation, never a browser-supplied actor.

Access tiers v1: `guest`, `authenticated`, `system`. Role/permission checks remain separate and are not inferred from access tier.

## 2. Principal contract

Principal identity is resolved from the current `require_local_access` flow and active `UserIdentity` record. Existing principal tokens are signed, expiring, audience/issuer-bound and version-revocable. The master `API_TOKEN` is only for privileged provisioning/token rotation and must never be accepted by landing task, conversation, capability or approval endpoints.

A principal is not authorized for a resource merely because a valid token exists. Every nested resource access verifies ownership in the same request/transaction context.

## 3. Guest contract

Guest session issuance is a new landing-specific contract; it is not implemented by the current `AuthGate` or auth routes.

- Guest token is an opaque, high-entropy bearer credential, distinct from principal tokens and master credentials.
- Backend stores only a verifier/hash plus session metadata; token is never persisted in browser local storage longer than the session policy permits. Prefer in-memory storage; if persistence is required for reload, use session-scoped storage and clear on logout/expiry.
- Session record contains `session_id`, credential verifier, policy version, created/last-seen/expiry timestamps, revoked state and abuse counters.
- Initial policy: public A0 interactions only; no private memory, private knowledge retrieval, principal resources, mutations, external communication, payments or account/security operations.
- Guest data is isolated to that guest session and expires with it. No cross-session memory or account conversion in v1.
- Rate, token, request and concurrency quotas are enforced server-side. Exact numeric deployment quotas are configuration, with conservative defaults set during implementation and load testing.
- Guest expiry/revocation fails closed. A guest cannot upgrade its own tier by editing claims or request payloads.

## 4. Resource ownership

Every conversation, task, step, approval, event stream, evidence reference and retrieval result has exactly one owning principal or guest-session scope. Queries must filter by actor scope before materializing the resource. Nested child IDs are not authority: every lookup checks parent ownership and child-to-parent relation.

When a principal is revoked/deactivated or a guest expires, access to associated private landing state is denied. Ownership changes invalidate pending approvals and active task authorization. Cross-principal sharing is not supported by this v1 contract.

## 5. Audit event contract

Audit records are append-oriented, server-generated and access-controlled. Minimum shape:

```json
{
  "event_id": "UUID",
  "occurred_at": "RFC3339",
  "request_id": "opaque-correlation-id",
  "task_id": "UUID or null",
  "actor": {"kind": "principal", "id": "opaque-id"},
  "action": "capability.execution.denied",
  "target": {"kind": "capability", "id": "resource.search"},
  "decision": {"outcome": "deny", "reason_code": "OWNERSHIP_CHECK_FAILED", "policy_version": "landing-policy-v1"},
  "approval_id": null,
  "capability_version": "1.0.0",
  "argument_digest": "sha256:<hex> or null",
  "result": {"status": "denied"},
  "redaction_version": "audit-redaction-v1"
}
```

Audit action names use stable dot-separated namespaces, including:
- `session.guest.created`, `session.revoked`;
- `conversation.created`, `task.accepted`, `task.cancelled`;
- `policy.decision`, `approval.requested`, `approval.approved`, `approval.rejected`, `approval.invalidated`;
- `capability.execution.started`, `capability.execution.succeeded`, `capability.execution.failed`, `capability.execution.reconciled`;
- `retrieval.access.denied`, `authentication.denied`.

Never audit raw access tokens, master credentials, provider keys, complete prompt/context, raw uploaded files, unredacted capability arguments or payment credentials. Store hashes and safe classifications instead. Audit reads are not exposed to guest sessions and require separate administrative authorization.

## 6. Retention and privacy boundary

This contract does not invent a legal retention period. Before production rollout, retention duration, deletion propagation, backup expiry, legal holds and user access/export rights must be approved in the privacy/security phase. Guest session expiry must purge or irreversibly anonymize guest-owned conversation/task/event content according to a documented retention job. Audit records follow a separately approved security retention policy.

## 7. Compatibility and implementation warning

The existing principal system is not a guest-session system. Do not implement guest behavior by treating missing authorization as `local`, by issuing a principal token, or by reusing the master API token. Existing development-only local fallback must not become a production guest bypass.
