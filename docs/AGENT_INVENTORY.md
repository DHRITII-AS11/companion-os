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
