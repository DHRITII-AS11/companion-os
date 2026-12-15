# Capability Registry, Policy and Approval Contracts

**Contract version:** 1.0.0  
**Phase:** 2 — Shared Technical Contracts

## 1. Purpose and registry invariants

The registry is the only executable capability catalogue. Models and clients may select a stable registered ID; neither may define code, permissions, schemas or execution targets. A capability adapter calls an existing application service with the authenticated actor and transaction context. Route handlers are not imported as service interfaces, and domain authorization remains authoritative.

Registry invariants:
- `capability_id` is globally unique, lowercase dot-separated and stable (for example, `resource.search`).
- `version` is semantic versioning. Breaking input/output or side-effect semantics require a major version.
- Every capability has typed input/output schemas, bounded arguments, a timeout, risk tier, permissions, guest policy, idempotency declaration and verification contract.
- Registry metadata is trusted server code/configuration; never accept registry definitions from the model or browser.
- Capability visibility and execution authorization are separate decisions.
- Registry changes require owner, security review, tests and a feature-flag rollout.

## 2. Capability metadata contract

| Field | Type | Required | Meaning |
|---|---|---:|---|
| `id` | string | yes | Stable identifier |
| `version` | semver | yes | Contract version |
| `name` | string | yes | User-facing label |
| `description` | string | yes | Safe concise description |
| `category` | enum | yes | `research`, `workspace`, `learning`, `productivity`, `creative`, `system` |
| `input_schema` | JSON Schema subset | yes | UI/model input validation; no executable/default side effects |
| `output_schema` | JSON Schema subset | yes | Typed result validation |
| `risk_tier` | enum | yes | A0–A4 architecture tier |
| `required_permissions` | string[] | yes | Server-defined permission identifiers |
| `guest_allowed` | boolean | yes | Defaults false; public informational operations only |
| `requires_confirmation` | boolean | yes | True for A2/A3 unless an explicitly reviewed policy says otherwise |
| `idempotency` | enum | yes | `none`, `natural_key`, `keyed` |
| `timeout_ms` | integer | yes | 100–120000 |
| `verification` | object | yes | `mode`: `authoritative_read`, `domain_receipt`, `none_read_only`; plus verifier ID |
| `availability` | enum | yes | `available`, `disabled`, `unavailable` |
| `feature_flag` | string/null | yes | Server-controlled rollout flag |
| `owner_workstream` | string | yes | Component owner assigned in Phase 3 |

The public `GET /capabilities` projection may omit internal permission identifiers, verifier names and feature-flag keys. It must include enough safe metadata for discoverability and accessible rendering. Input schema exposure is restricted to a safe JSON Schema subset: `type`, `properties`, `required`, `enum`, `minLength`, `maxLength`, `minimum`, `maximum`, `items`, `description`; disallow `$ref` to remote URLs, executable formats, dynamic references and arbitrary UI extensions.

## 3. Risk tiers and default policy

| Tier | Definition | Default policy |
|---|---|---|
| A0 | Public/static explanation or public data | Allow within public limits |
| A1 | Principal-scoped read-only access | Allow only after actor, ownership and source authorization |
| A2 | Reversible low-impact mutation | Explicit confirmation by default; may be auto-approved only by an explicit, audited user policy for that exact capability class |
| A3 | Consequential external communication, publishing, payment, deletion, account/security change or production deployment | Per-action explicit confirmation, strong authorization/step-up where required, idempotency, audit and authoritative verification |
| A4 | Unregistered unrestricted shell/filesystem/network, credential extraction or policy bypass | Deny; no override path in v1 |

Unknown capability, unknown tier, missing permission, schema mismatch, unavailable dependency, expired session or policy-service failure => deny/fail closed. The client cannot lower risk or set `requires_confirmation=false`.

## 4. Policy decision contract

Every proposed step receives a server-generated decision:

```json
{
  "decision_id": "UUID",
  "outcome": "require_approval",
  "reason_code": "RISK_REQUIRES_CONFIRMATION",
  "policy_version": "landing-policy-v1",
  "actor": {"kind": "principal", "id": "opaque-id"},
  "task_id": "UUID",
  "step_id": "UUID",
  "plan_revision": 1,
  "capability": {"id": "creator.draft.create", "version": "1.0.0"},
  "argument_digest": "sha256:<hex>",
  "target_digest": "sha256:<hex>",
  "effect_summary": "Create a draft in the selected workspace.",
  "evaluated_at": "RFC3339",
  "expires_at": "RFC3339"
}
```

Outcomes: `allow`, `deny`, `require_approval`. A decision is not itself an execution grant unless the outcome is `allow` and all runtime checks still pass immediately before invocation. A `require_approval` decision creates a pending approval bound to all fields above.

## 5. Approval contract and invariants

Approval record fields:
- `approval_id`, `task_id`, `step_id`;
- `actor_id` and actor kind;
- `plan_revision`;
- `capability_id` and exact `capability_version`;
- canonical JSON argument digest (SHA-256);
- target/effect digest;
- `status`: `pending`, `approved`, `rejected`, `expired`, `invalidated`, `consumed`;
- `created_at`, `expires_at`, `decided_at`, `consumed_at`.

Canonicalization uses RFC 8785 JSON Canonicalization Scheme before hashing. The raw secret-bearing arguments are never included in the approval UI or audit payload. The server re-computes the digest immediately before execution.

An approval is valid only when actor, task, step, plan revision, capability ID/version, argument digest, target digest and expiry all match. Any plan edit, argument edit, capability version change, ownership change, policy version revocation or expiry invalidates the approval. Approval is one-time, transactionally consumed, and replay-safe. Approval of one step does not approve sibling or subsequent steps.

## 6. Existing runtime mapping (not an assertion of equivalence)

The current `backend/app/agent_runtime.py` exposes specialist allowlists, typed Pydantic request bodies, explicit plan confirmation and owner-scoped resources. Its current tools include resource/memory search, analytics, Academy paths, draft/workspace/task/reminder creation. This is a bounded existing agent runtime, not yet the landing registry contract: it does not implement this full versioned metadata, policy-decision, immutable plan digest and approval lifecycle. Phase 3+ implementation must wrap/reuse it without bypassing domain authorization or duplicating the existing registry.

## 7. Execution result and verification

Each capability result is normalized:
```json
{
  "status": "succeeded",
  "result": {"type": "object"},
  "user_summary": "Draft saved.",
  "evidence": [{"kind": "resource", "reference": "opaque-id", "label": "Draft"}],
  "verification": {"status": "verified", "method": "authoritative_read", "verified_at": "RFC3339"}
}
```

Allowed result statuses: `succeeded`, `failed`, `unknown`, `blocked`. `unknown` requires reconciliation before retry. A model-generated summary is not verification. Evidence references must be actor-authorized and safe to disclose.

## 8. Initial v1 capability policy

- Guest: public informational A0 only; no private retrieval, memory, or mutations.
- Authenticated: A0/A1 after ownership checks; A2/A3 only when explicitly registered and approved.
- A4: prohibited.
- Current agent tools are not automatically enabled for landing. Each is individually reviewed, mapped to an ID/version, and given a schema, risk, permission, verification and test suite before registry exposure.
