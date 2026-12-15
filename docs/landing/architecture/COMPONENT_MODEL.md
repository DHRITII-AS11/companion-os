# Component Model and Ownership Boundaries

**Phase:** 1 — Architecture  
**Status:** Proposed architecture; concrete file ownership belongs to Phase 3.

| Component | Responsibility | Must not own |
|---|---|---|
| Landing Shell | Public/guest landing route, responsive composition, workspace navigation | Authorization, planning, persistence |
| Conversation Surface | Timeline, composer, progress presentation, citations/evidence | Model calls or tool execution |
| Task Surface | Plan preview, progress, approvals, results and recovery UI | Approval policy or task truth |
| Capability Cards | Discoverability, status and capability entry points | Permission enforcement |
| Companion Renderer | 3D scene, animation, visemes and fallback | Conversation truth, task state, permissions |
| Voice Adapter | Browser speech APIs, permission prompts, transcript/playback | Backend identity or provider credentials |
| Interaction Gateway | Validation, session resolution, limits, correlation and error normalization | Domain business logic |
| Orchestrator | Plan lifecycle, scheduling, checkpoints, cancellation and synthesis | Direct SQL bypass or arbitrary tools |
| Model Router | Provider selection, bounded inference and schema-constrained output | Permission decisions |
| Context Builder | Conversation context and authorized retrieval | Cross-principal search |
| Capability Registry | Trusted metadata, schemas, risk, permission and availability | Model-defined executable code |
| Capability Adapters | Invoke existing domain services | Bypassing domain authorization |
| Policy Evaluator | Access tier, ownership, risk and confirmation | UI-only enforcement |
| Task Repository | Durable state and transition checks | Model-generated state transitions |
| Audit/Telemetry | Security events and operational measurements | Secrets or raw sensitive prompts by default |

## Integration boundary

Landing components depend on stable application service interfaces, not arbitrary route handlers or direct database operations. Existing route handlers are transport adapters, not preferred orchestration dependencies. Where business logic is embedded in route modules, later work must extract or wrap it with tests before landing integration.

## Capability registration lifecycle

1. Owner defines purpose, typed input/output, side-effect class, permissions, timeout and verification.
2. Registry validates unique stable identifier and version.
3. Security review checks least privilege, tenant scoping and prompt-injection exposure.
4. Capability is enabled behind a feature flag and principal policy.
5. Integration tests verify denial and success paths.
6. Runtime exposes safe availability metadata to the UI.
7. Deprecation preserves compatibility for active tasks and returns a stable unavailable result.

No model-generated arbitrary function definition is executable. The model selects only identifiers already registered by trusted server code.

## Frontend boundaries

The landing may share design tokens, API transport and reusable primitives with the existing frontend. Preserve the current authenticated workspace route and state model. Avoid duplicate competing auth gates. 3D and voice load lazily and must not block text interaction.

## Backend boundaries

Gateway/orchestrator are application-layer components inside FastAPI initially. Capability adapters call existing application services with authenticated principal and transaction context. Authorization is checked at task admission and again at the domain resource boundary; domain authorization is authoritative.

Concrete endpoint payloads and event names belong to Phase 2. Branch and file ownership belong to Phase 3.
