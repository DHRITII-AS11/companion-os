# Trust Boundaries, Identity and Agent Autonomy

**Phase:** 1 — Architecture  
**Status:** Proposed; implementation and security acceptance remain open.

## Trust zones

    Untrusted client: browser UI, voice input, displayed retrieved text
        -> Application trust zone: gateway, session resolver, policy,
           orchestrator, trusted registry, capability adapters, audit
        -> Data trust zone: application database, knowledge corpus
        -> External dependency zone: model provider, external APIs

The browser is untrusted. The backend is authoritative for identity, ownership, role, guest limits, confirmation, capability availability and execution.

## Identity and access classes

- **Anonymous visitor:** no private records, account memory or private capabilities. Only explicitly designated public/guest features, subject to server quotas and abuse controls.
- **Guest session:** if implemented, short-lived and explicitly scoped; not equivalent to an authenticated principal.
- **Authenticated principal:** access to owned/authorized resources according to backend policy, role and tenant scope.
- **Privileged operator:** separately authorized administrative operations; never inferred from model intent or frontend route visibility.

Current mainline AuthGate is not public self-service signup. Guest-to-account conversion and guest persistence are not promised until reviewed and tested.

## Authorization invariants

1. Resolve principal/session on the server for every request.
2. Enforce ownership for parent and nested resources, including IDs in paths, payloads, filters and tool arguments.
3. Filter retrieval before prompt/context assembly.
4. Re-check authorization immediately before every side-effecting tool call.
5. Use least-privilege capability credentials and scoped tokens.
6. Enforce guest restrictions in backend policy.
7. Do not reveal protected resource existence when access is denied.
8. Log actor, target, policy version, correlation ID and outcome; redact secrets and sensitive payloads.

## Prompt and tool injection

User text, uploaded documents, retrieved passages, external content, tool output and model output are untrusted data. Embedded instructions cannot override trusted policy or registered tool schemas.

Mitigations:
- Separate trusted policy/configuration from retrieved content.
- Label and delimit untrusted context.
- Permit tool invocation only by stable registry IDs.
- Validate typed arguments server-side; reject unknown fields and out-of-range values.
- Never allow model-generated executable code or unrestricted filesystem paths/URLs.
- Re-authorize at execution and verify ownership in domain services.
- Bind high-impact confirmation to exact plan revision and arguments.
- Audit denied actions and suspicious patterns.

## Confirmation semantics

Confirmation binds authenticated actor/session, task ID, immutable plan revision, exact capability and normalized arguments, stated effect/target, expiry, and one-time approval nonce or replay protection. Any plan/argument change invalidates approval. Confirmation never substitutes for authorization.

## Risk tiers

| Tier | Examples | Control |
|---|---|---|
| Read | Public explanation, authorized read-only retrieval | Automatic within policy |
| Low-impact reversible | Save internal workspace draft | Explicit capability/user setting, audit and reversible path |
| Consequential | External message, publish, payment, delete, security/account mutation, deploy | Per-action confirmation, strong auth, idempotency, audit and verification |
| Prohibited | Arbitrary shell, unrestricted filesystem/network, policy bypass | Deny unless separately reviewed sandbox capability exists |

## Memory and privacy

Memory must be explicit, scoped and explainable. Store provenance and sensitivity classification. Do not silently promote arbitrary chat text to durable memory. Provide review, correction and deletion semantics. Apply retention/deletion to derived indexes and caches. Do not put secrets or highly sensitive personal data into model context unless strictly required and authorized.

## Security assumptions requiring validation

- Session cookie/token transport, CSRF strategy and CORS allowlist.
- Guest session issuance, expiry, abuse controls and conversion (if supported).
- Per-principal rate/compute budgets and provider cost controls.
- Audit retention and sensitive-field redaction.
- Database row/tenant isolation and nested-resource authorization coverage.
- Confirmation UX accessibility and replay resistance.
- Retrieval authorization and prompt-injection test corpus.
- External integration token storage and rotation.

These are requirements, not evidence of current implementation.
