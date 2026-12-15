# Agent Inventory and Orchestration Audit

**Baseline:** `main` at `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5`

## Specialist catalogue

Source of truth: `backend/app/catalog.py`

| Key | Name | Declared scope |
|---|---|---|
| `research` | Research Agent | Research briefs and source checklists |
| `tutor` | Academic Tutor | Concept explanations and lesson scaffolding |
| `problem_solver` | Problem-Solving Agent | Practice plans and algorithm hints |
| `engineer` | Engineering Agent | Implementation plans and review checklists |
| `debugger` | Debugging Agent | Root-cause analysis and reproduction plans |
| `creator` | Creator Agent | Platform-specific content drafts |
| `career` | Career Agent | Internship and freelancing preparation |
| `reviewer` | Quality Reviewer | Completeness and consistency review |

## Two existing orchestration paths

### 1. Mission workflow

Files: `backend/app/services.py`, `backend/app/main.py`, `backend/app/models.py`

- Mission plans can be model-generated and validated against the agent catalogue.
- Plans require at least one working specialist and include a final reviewer.
- Each specialist produces a bounded structured artifact.
- Local read-only tool results are attached to specialist context.
- Workflow and workflow-step records persist state.
- The implementation checkpoints each step and resumes without replaying completed outputs.
- The API documentation explicitly states that a completed mission means local handlers finished, not that real-world work or external actions are complete.

### 2. Registered-tool agent runtime

File: `backend/app/agent_runtime.py`

- Specialist-specific `TOOL_PERMISSIONS` are enforced server-side.
- Registered read tools include resource search, memory search, growth analytics and Academy paths.
- Some specialists have narrowly scoped application write capabilities.
- Plans are persisted as `agent_plan` resources.
- Explicit confirmation is required before plan execution.
- Plan state uses conditional updates/checkpointing to reduce concurrent execution races.
- Completed checkpoints are immutable; execution errors block the plan and preserve state for recovery.
- The runtime does not expose arbitrary shell, filesystem, network, payment or publishing tools by default.

## Legacy read-only tool path

File: `backend/app/agent_tools.py`

The older mission executor has a separate allowlist and bounded read-only operations. It is not identical to the newer runtime registry. This duplication is a consolidation concern, not a reason to create a third registry.

## Gaps

1. Two orchestration paths have overlapping agent and tool concepts.
2. There is no single documented canonical agent execution event/state contract spanning missions and agent plans.
3. General durable background workers, queue delivery guarantees and distributed cancellation were not established by the inspected files.
4. Model-generated plans/artifacts are structurally validated but are not evidence that the proposed work is correct or executed.
5. No dedicated comprehensive prompt-injection suite for tool-result and retrieved-context attacks was located in the inspected test files.
6. Tool permissions must remain independent of model-generated tool proposals; runtime revalidates tool permissions, which should be preserved.

## Phase 1 direction

- Reuse the existing catalogue and registered-tool runtime.
- Compare the mission workflow and registered-tool runtime before deciding which is canonical for each use case.
- Share typed schemas, permission policy and audit metadata where possible.
- Keep deterministic artifact generation visibly separate from configured-model generation.
- Preserve confirmation, ownership checks, idempotency and checkpoints.
- Require reviewer outputs to state missing evidence; never infer success from generated prose.
- Do not grant agents unrestricted operating-system or external-account capabilities as part of gateway work.


## Chat 00 architecture decision — approved (2026-12-15)

**Decision source:** Chat 00 formal Phase 0 architecture decision recorded in PR #41 comment 7724188966, reviewing audit head `86898d7b041765b32c849bf0e72ff09a4ac1806f`. The decision is authoritative for Chat 03 Phase 1 planning; it does not authorize merge, deployment, or runtime implementation in Phase 0.

### Gateway and model integration
- One backend-owned, versioned Intelligence Gateway is the canonical entry point for landing Companion intelligence. It is an application boundary, not another model client or autonomous runtime.
- Reuse `backend/app/llm.py` behind a small adapter protocol. Preserve existing kernel/domain API compatibility during incremental migration.
- The gateway owns actor/conversation resolution, validation, correlation, rate/budget policy, redacted telemetry, authorized context assembly/provenance, model policy and adapter invocation, task lifecycle, approval, event projection, result verification, consistent errors and deterministic fallback signalling.
- Clients do not call model vendors directly. Model outputs are untrusted proposal data; backend authorization and execution remain deterministic.
- Automatic provider failover is not approved until privacy, residency, retryability, suitability and failure semantics are specified.

### Orchestration convergence
- `backend/app/agent_runtime.py` is the canonical registered-capability execution and authorization boundary.
- `services.py` legacy mission workflow remains a compatibility/planning surface during migration; it must not remain a second independent tool authorization/execution system.
- Keep the specialist catalogue as canonical agent identity. Migrate mission steps incrementally to typed task/step contracts and registered capability IDs; route all tool execution through registered-tool permission and confirmation checks.
- Preserve legacy API compatibility until parity tests pass. Do not delete or rewrite legacy paths before parity is demonstrated.
- No unrestricted shell, filesystem, network, payment, publishing, or external-account actions are authorized by this decision.

### Memory, retrieval, consent and deletion
- Memory is principal-owned. Guest sessions have no private memory access or durable memory writes.
- Conversation-derived memory extraction is explicit opt-in, visible and revocable; store source provenance, timestamps, category, owner, consent basis and lifecycle state. Support inspect, correct, delete and opt-out. No training or unrelated use. Do not invent a universal retention period before category policy is defined.
- Retrieval must enforce document/resource ownership before retrieval and context assembly. Every result carries source type, stable resource/document ID, chunk ID, owner/access scope, retrieval mode, score, timestamp and available document version/content hash.
- Citations may only reference actor-visible retrieved sources; provenance is not independent claim verification. Retrieved content remains untrusted and cannot change policy, identity, consent or permissions.
- Deletion/revocation immediately removes content from new retrieval, with derived indexes, caches and summaries invalidated or verifiably purged under a documented retention policy. Backups follow documented backup expiry; do not claim instantaneous physical erasure.
- Consent is purpose-specific, explicit, timestamped, actor-attributed, inspectable and revocable. Deletion cascades logically across source and derived records with an auditable result; preserve only minimal required tombstones, not deleted content.
- Voice/audio retention remains governed by Chat 04's separate contract.

### Ownership boundary
Chat 03 owns gateway integration, orchestration, model adapter abstraction/policy integration, intelligence context assembly, memory/retrieval integration and provenance, registered-capability orchestration integration (not global capability policy registry), AI evaluation/security regression tests, and its own documentation/tests.
Chat 03 does not own the 3D renderer/avatar, landing UI or microphone controls, STT/TTS/VAD/audio transport, capability-card presentation, guest identity/authentication core, global contracts/central route registration/protected cross-workstream files, or final integration/release acceptance. Shared schemas/events must be proposed through Chat 00 and coordinated with affected owners.

### Phase 1 branch and baseline
- Approved branch: `feat/landing-ws03-intelligence-gateway`.
- Base: latest accepted Phase 2 contract baseline `docs/landing-phase2-contracts`, contract version `1.0.0`.
- Incorporate later accepted governance changes only as coordinated by Chat 00. Declare dependency PRs explicitly.
- Do not branch from unrelated workstream branches or directly from `main` while the landing contract stack remains unmerged.
