# Companion OS Living Intelligence Landing — Architecture

**Phase:** 1 — Master Technical Architecture  
**Status:** ACCEPTED — Phase 1 architecture baseline; not an implementation or API contract  
**Baseline:** main at 7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5  
**Scope:** Public/guest landing experience and authenticated Companion OS entry experience.

## 1. Architecture decision

Build the Living Intelligence Landing as a new experience that composes existing Companion OS capabilities behind a thin interaction gateway and policy-enforcing orchestration layer. Do not rebuild the existing workspace, 3D renderer, knowledge library, agent runtime, or authentication foundation. Do not expose internal service modules directly to the browser.

The experience is an agentic product, not a static chat skin: it must interpret an outcome, inspect authorized context, plan, select registered capabilities, execute permitted steps, verify results, maintain task state, and communicate progress. Autonomy is bounded by server-side permissions and confirmation gates. Repeating seeded content is not sufficient; the system must use real connected capabilities when available and accurately disclose when a capability is unavailable.

## 2. System context

The landing client is a new presentation surface. It is not a replacement for the authenticated workspace shell in frontend/src/App.tsx. The current workspace remains the destination for existing domain workflows until an explicit migration plan is approved.

    User
      -> Living Intelligence Landing (UI, conversation, task/capability cards)
      -> Interaction Gateway (session, validation, limits, correlation)
      -> Companion Orchestrator
          -> Policy and Permission Evaluator
          -> Model Router <-> Configured Model Provider
          -> Context Builder <-> Memory / Knowledge Retrieval
          -> Trusted Capability Registry
              -> Existing Agent Runtime / Domain Services
                  -> Existing Application Database / External APIs
          -> Result Verification
          -> Task State + Audit + Observability
      <- ordered progress/result events
      -> 3D Companion and Voice Presentation

This is a logical diagram, not a claim that every box is a separately deployed service. Initial implementation may remain within the existing FastAPI application, provided module boundaries, authorization and failure isolation are explicit.

## 3. Logical layers

1. **Experience layer** — landing shell, responsive UI, conversation timeline, task cards, capability cards, progress/error states, 3D companion and voice controls. Renders state; does not authorize actions.
2. **Interaction gateway** — browser-facing entry, request validation, authenticated/guest session resolution, correlation IDs, rate limiting, transport adaptation and normalized errors.
3. **Orchestration layer** — intent interpretation, task decomposition, specialist selection, plan lifecycle, step scheduling, checkpointing, cancellation, retries and completion synthesis.
4. **Intelligence layer** — model routing, prompt/context assembly, retrieval, conversation memory and planner assistance. Model output is untrusted and never grants permissions.
5. **Capability execution layer** — registered tools/adapters over existing backend services and agent runtime. Each operation has typed schemas, bounded arguments, policy metadata, principal scope, timeout and audit behavior.
6. **Trust, persistence and operations layer** — authentication, authorization, guest policy, durable task/conversation state, audit events, telemetry, feature flags and deployment configuration.

## 4. Existing components to reuse

| Capability | Existing implementation | Architectural treatment |
|---|---|---|
| Workspace | frontend/src/App.tsx | Preserve authenticated workspace; landing is a separate route/shell. |
| API transport | frontend/src/api.ts | Reuse central transport conventions; no parallel ad-hoc fetch layer. |
| 3D companion | frontend/src/components/Companion3D.tsx | Reuse renderer, GLB/procedural fallback, animation and viseme hooks. |
| Agent runtime | backend/app/agent_runtime.py, agent_tools.py | Reuse registered specialist/tool execution and approval concepts; extend only through reviewed adapters. |
| Companion intelligence | backend/app/companion_intelligence.py | Reuse curated knowledge and intent/context behavior, not as the sole intelligence engine. |
| Model inference | backend/app/llm.py and config | Reuse optional OpenAI-compatible inference boundary; provider absence means truthful degraded mode. |
| Knowledge/RAG | backend/app/knowledge_library.py | Reuse ingestion/retrieval. BM25 fallback and optional local embeddings are current; no managed vector DB is assumed. |
| Auth/principals | Existing auth routes/models and frontend/src/AuthGate.tsx | Reuse after security integration lineage review; current main is not public self-service signup. |
| Voice | Browser speech recognition/synthesis and avatar viseme integration | Progressive enhancement; do not claim full-duplex neural voice transport. |

## 5. Core interaction lifecycle

1. Resolve session, principal and access tier.
2. Validate input, request size, rate limit and correlation ID.
3. Classify request: conversation, retrieval, capability action, or mixed task.
4. Build scoped context from conversation state and authorized knowledge.
5. Produce a proposed plan with typed capability references and expected effects.
6. Evaluate each step against access tier, ownership, risk, confirmation and capability availability.
7. Execute eligible steps through registered backend adapters. Consequential or irreversible actions pause for explicit confirmation.
8. Persist step outcomes and audit events; stream status without exposing secrets or sensitive tool payloads.
9. Verify results from authoritative service/database state rather than trusting model claims.
10. Generate a grounded response with outcome, performed actions, evidence, partial failures and next required user action.
11. Update task/conversation state and companion presentation.

A model may propose a plan; only deterministic server-side policy may authorize execution.

## 6. Agentic autonomy model

| Tier | Operation class | Default behavior |
|---|---|---|
| A0 | Public/static explanation and non-sensitive retrieval | Automatic. |
| A1 | Principal-scoped read-only data access | Automatic only after server authorization and ownership checks. |
| A2 | Reversible, low-impact workspace mutation | Only when capability and user settings explicitly permit; otherwise confirm. |
| A3 | External communication, publishing, payment, deletion, account/security change, production deployment | Explicit per-action confirmation, strong authorization, idempotency, audit and verification. |
| A4 | Unregistered unrestricted shell/filesystem/network or policy bypass | Prohibited by default. |

This taxonomy is a policy target, not a claim that all tiers exist today. The current agent runtime is bounded and synchronous; durable asynchronous orchestration is a design target requiring implementation and tests.

## 7. State domains

Keep distinct state domains rather than one opaque chat blob:

- Conversation: messages, selected conversation, context references and user-visible summary.
- Task: task ID, intent, plan revision, status, steps, approvals, attempts, outputs, cancellation and verification.
- Session: authenticated principal or guest session, expiry and access tier.
- Capability: registry version, availability, required permissions and health.
- Memory: user-authorized durable preferences/facts with provenance, sensitivity and retention rules.
- Presentation: avatar expression, listening/working/speaking/error state; never authoritative for execution.
- Audit: actor, operation, target, authorization decision, confirmation, timestamps, correlation ID and outcome.

Task state must survive page refresh and transient disconnect once durable orchestration is implemented. UI state is not a source of truth.

## 8. Trust boundaries and authorization

- Browser is untrusted. It never holds master credentials, provider keys, signing secrets or privileged service tokens.
- Backend is authoritative for identity, ownership, role, guest limits, confirmation, capability availability and execution.
- Guest restrictions are enforced by backend policy, not hidden buttons or client-side flags.
- Every nested resource operation verifies ownership at the point of access.
- Retrieved documents, web content, tool output and model output are untrusted data, not instructions.
- Model output is schema-validated; only stable server-registered capability IDs can be invoked.
- Authorization is checked immediately before every side-effecting operation.
- Approval is bound to actor, task, immutable plan revision, exact capability/arguments and expiry. A changed plan invalidates approval.

Current mainline AuthGate is not a public self-service signup flow. Guest-to-account conversion and guest persistence are not promised until a reviewed auth design and acceptance tests exist.

## 9. Retrieval and grounding

Retrieval is principal-scoped and filtered before context assembly. Store provenance/source references with retrieved context. The model must distinguish internal curated knowledge from current external facts; evergreen content must not be represented as live market or web data. Empty, stale or unauthorized retrieval results must produce uncertainty or a request for context, never fabricated grounding.

## 10. Transport and progressive delivery

Use the existing HTTPS API origin and central frontend API transport. The interaction stream may use Server-Sent Events or WebSocket after transport, hosting, auth and reconnect constraints are validated in Phase 2. Architecture requires ordered correlated events and reconnect semantics, not a premature transport commitment.

Text interaction is baseline and must work without microphone permission, voice synthesis, configured model provider, dense embedding dependencies or final custom GLB. Voice, richer animation and optional inference are progressive enhancements.

## 11. Reliability and failure behavior

- Provider unavailable: supported deterministic/retrieval fallback or explicit degraded error.
- Retrieval empty/stale/unauthorized: disclose uncertainty; never fabricate evidence.
- Tool timeout: outcome is unknown until reconciled; do not blindly retry non-idempotent actions.
- Partial plan failure: preserve successful evidence, mark blocked/failed steps and offer safe recovery.
- Stream disconnect: reconnect to authoritative task state.
- Invalid model output: reject, retry within bounded policy, then fail safely.
- Permission denial: no side effect; explain safely without disclosing protected resource existence.
- Cancellation: stop future eligible steps and report already-completed side effects accurately.

## 12. Non-functional requirements

- Security: server-side authorization, least privilege, principal isolation, secret isolation, rate limits, audit and prompt-injection defenses.
- Privacy: data minimization, explicit memory controls, provenance, retention/deletion and no cross-principal retrieval.
- Accessibility: keyboard and screen-reader support, reduced motion, captions/transcripts and non-voice parity.
- Performance: fast shell render; lazy-load 3D/voice; bounded context/token sizes; timeouts/cancellation; p50/p95 instrumentation.
- Resilience: explicit degraded modes, reconnect, idempotency, bounded retries and recoverable task states.
- Observability: structured logs, correlation IDs, task/step metrics, provider latency/cost, tool outcomes and redacted audit trails.
- Maintainability: modular boundaries, typed schemas, contract tests, feature flags and backward-compatible evolution.

Numeric SLOs, event schemas, endpoint contracts, database schema and formal retention periods are deferred to Phase 2 and later acceptance planning.

## 13. Deployment topology

Current footprint: frontend static hosting via Cloudflare Workers configuration; FastAPI service configured for Render; PostgreSQL production configuration and SQLite local development. Initially keep gateway/orchestrator in the existing backend deployment. No separate microservice, queue, Redis, vector database, streaming broker or model-serving fleet is assumed. Introduce these only when measured requirements and operational ownership justify them.

## 14. Phase 1 non-goals

No runtime implementation, database migration, endpoint changes, auth redesign, open-PR merge, model training platform, unrestricted autonomous shell/computer agent, final 3D asset production, voice infrastructure replacement or production SLO certification.

## 15. Phase 1 exit criteria

- Logical and deployment architecture documented.
- Existing components and reuse boundaries identified.
- Trust boundaries, access tiers and autonomy/confirmation model defined.
- Request, task, retrieval, execution and verification lifecycles documented.
- State domains, transport requirements, failure behavior and NFRs documented.
- Assumptions, unresolved decisions and Phase 2 contract inputs listed.
- Architecture review completed and documentation PR checks pass.

**Decision:** Phase 1 architecture baseline accepted after completion of the architecture notes, consistency review and exact-head required GitHub Actions checks. This acceptance does not certify runtime implementation, preview deployment or production readiness.
