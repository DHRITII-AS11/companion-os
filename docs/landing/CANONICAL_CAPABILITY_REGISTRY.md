# Landing canonical capability registry

## Binding

Landing now uses one concrete backend registry and a single injected service graph:

- `PrincipalCapabilityRegistry`: canonical versioned descriptors and lookup.
- `PrincipalReadOnlyCapabilityPolicy`: active-principal, feature-gate, argument and risk checks.
- `DatabasePlanBoundApprovalConsumer`: owner-scoped, exact-plan approval consumption; one-time conditional transition from `approved` to `consumed` in the caller's database transaction.
- `PrincipalReadOnlyCapabilityExecutor`: typed in-process execution with explicit actor predicates and bounded result projections.

The graph is created by `default_landing_capability_service()` and injected into the Landing router. `GET /api/v1/landing/capabilities` now returns the authenticated principal's server-filtered catalogue rather than a hard-coded empty list.

## Registered capabilities in this increment

| ID | Version | Risk | Behavior |
| --- | --- | --- | --- |
| `resource.search` | `1.0.0` | A1 | Searches only the active principal's resources and explicitly shared catalogue types. |
| `memory.search` | `1.0.0` | A1 | Searches only memory records owned by the active principal. |

Both operations are read-only. Their result projections omit arbitrary payloads and return bounded metadata/content. Guest discovery is disabled for both.

No write, external integration, publishing, payment, shell, filesystem or A2/A3/A4 capability is registered. Unknown capability IDs and versions are denied. The `LANDING_CAPABILITIES_ENABLED` environment flag is **off by default** and must be explicitly set to `true` to expose discovery and execution. When false or unset, the registry returns no entries and refuses resolution.

## Approval contract

The approval consumer binds a persisted approval record to the actor, task, step, plan revision, capability ID/version, canonical argument digest and target/effect digest. It requires the database session's principal context to match the actor and atomically changes one matching approval from `approved` to `consumed`. A second consume, cross-principal consume, changed plan revision, changed arguments or changed target digest fails.

The approval issuer helper is intentionally not exposed as a route in this increment. A future approval endpoint must first verify task ownership, current plan revision, the exact capability/arguments/effect, and explicit user confirmation before calling it. UI confirmation alone is not authorization.

## Security boundaries

- Registry discovery requires an active authenticated principal; no guest/anonymous principal is inferred.
- Policy and executor both validate the actor. The executor additionally requires `db.info["principal_id"] == actor_id`.
- Resource search uses explicit owner predicates plus the repository's allowlisted shared resource types.
- Memory search always uses `Memory.owner_id == actor_id`.
- No legacy agent handler is exposed as a Landing capability; those handlers do not all satisfy this registry's actor-scoped contract.
- A1 reads do not consume approvals. The database-backed approval consumer is available for future A2/A3 registration, but no such action can currently resolve from the registry.

## Verification

`backend/tests/test_landing_canonical_capabilities.py` covers service dependency injection, active-principal discovery, feature disablement, policy rejection, cross-principal resource/memory isolation, database-principal mismatch, unknown write denial, and exact one-time approval consumption.
