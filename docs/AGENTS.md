# Agent Runtime

Specialists: Research, Academic Tutor, Problem-Solving, Engineering, Debugging, Creator, Career and Quality Reviewer.

Each mission stores an objective, ordered steps, assigned specialist, instruction, status and output. Local handlers create structured planning deliverables. The specialist tool runtime can also execute registered local application tools; it does not execute arbitrary code or take unapproved external actions.

## Capability registry

- `GET /api/v1/agents/registry` returns each specialist's scope and effective role-scoped tools, including read/write classification.
- `GET /api/v1/agents/tools` returns the flattened tool catalogue.

`backend/app/agent_runtime.py` owns the active role-to-tool allowlist. Read capabilities include local resource search, saved-memory retrieval, growth analytics and Academy path inspection. Bounded write capabilities include creating a task in an existing workspace, creating an editable Academy course outline and creating an unpublished Creator draft. Inputs are validated and every successful tool invocation is audited.

The runtime does not expose shell, arbitrary Python, unrestricted filesystem, generic network, payment, credential or external publishing tools. Publishing and payment remain separate user-facing workflows with their own explicit confirmation and credential boundaries. `backend/app/agent_tools.py` contains the earlier read-only helper implementation; the active registry and plan routes are in `agent_runtime.py`.

## Approval-first execution plans

- `POST /api/v1/agents/{agent_key}/plans/propose` creates a deterministic or optional-model proposal restricted to the specialist's read-only tools.
- `POST /api/v1/agents/plans` creates a user-reviewed plan containing registered tools that the selected specialist is allowed to invoke.
- `GET /api/v1/agents/plans` and `GET /plans/{id}` expose plan history and checkpoints.
- `POST /api/v1/agents/plans/{id}/recover` requires explicit confirmation and a five-minute expired execution lease. It converts an abandoned running step into a failed checkpoint; it never automatically replays a potentially side-effecting operation.
- `POST /api/v1/agents/plans/{id}/execute` requires `{ "confirm": true }` before any step runs.
- `PATCH /plans/{id}/steps/{step_id}` lets the user correct a failed step's arguments without changing completed checkpoints.
- `POST /plans/{id}/cancel` cancels a proposed or blocked plan.

Execution is sequential and checkpointed. Execution claims use a database compare-and-swap so two requests cannot both claim the same proposed/blocked plan. Completed steps are not replayed when a later step fails; a failed step can be corrected and retried. Expired in-process executions can be recovered into blocked checkpoints after five minutes; users must inspect possible side effects before retrying. Each successful tool call creates an audit record. Plan proposals never execute automatically, and write-capable steps require the user's explicit plan-execution confirmation.

## Operational boundaries

The local runtime runs synchronously inside the application process and persists checkpoints, but it is not a distributed worker pool. Public multi-user deployment still needs durable queue leases, ownership isolation, shared throttling, cancellation semantics across workers, independent external-result verification and a security review.
