# Agent Runtime

Specialists: Research, Academic Tutor, Problem-Solving, Engineering, Debugging, Creator, Career and Quality Reviewer.

Each mission stores an objective, ordered steps, assigned specialist, instruction, status and output. Local handlers create structured planning deliverables. The specialist tool runtime can also execute registered local application tools; it does not execute arbitrary code or take unapproved external actions.

## Capability registry

`backend/app/agent_runtime.py` owns the active role-to-tool allowlist. Read capabilities include local resource search, saved-memory retrieval, growth analytics and Academy path inspection. Bounded write capabilities include creating workspaces, tasks, measurable goals, timezone-aware reminders, editable Academy course outlines and unpublished Creator drafts. Direct write invocation and plan execution require explicit confirmation; specialist allowlists, bounded inputs and audit records are enforced.

The runtime does not expose shell, arbitrary Python, unrestricted filesystem, generic network, payment, credential or external publishing tools. Publishing and payment remain separate user-facing workflows with their own explicit confirmation and credential boundaries. `backend/app/agent_tools.py` contains the earlier read-only helper implementation; the active registry and plan routes are in `agent_runtime.py`.

## Approval-first execution plans

- `POST /api/v1/agents/{agent_key}/plans/propose` creates a deterministic or optional-model proposal restricted to the specialist's read-only tools.
- `POST /api/v1/agents/plans` creates a user-reviewed plan containing registered tools that the selected specialist is allowed to invoke.
- `GET /api/v1/agents/plans` and `GET /plans/{id}` expose plan history and checkpoints.
- `POST /api/v1/agents/plans/{id}/execute` requires `{ "confirm": true }` before any step runs.
- `PATCH /plans/{id}/steps/{step_id}` lets the user correct a failed step's arguments without changing completed checkpoints.
- `POST /plans/{id}/cancel` cancels a proposed or blocked plan.

Execution is sequential and checkpointed. Completed steps are not replayed when a later step fails; a failed step can be corrected and retried. Each successful tool call creates an audit record. Plan proposals never execute automatically, and write-capable steps require the user's explicit plan-execution confirmation.

Plan claims, every step-start and step-completion checkpoint, cancellation and interrupted-run recovery use conditional database state transitions. A stale request receives HTTP 409 rather than overwriting a newer state. Each transition compares both the allowed lifecycle state and the row's last-update timestamp. Local tool writes, their audit record and the completed checkpoint commit in the same database transaction; if a worker loses its lease, that transaction rolls back rather than leaving a side effect without its checkpoint. Cancelled plans are terminal; running plans cannot be cancelled by rewriting their status. The five-minute lease is renewed at each checkpoint; recovery measures inactivity from the latest heartbeat, not total plan age. Recovery marks the uncertain in-flight step failed and never automatically replays it.

Agent plans, search results, memories, workspaces, tasks and execution audit records are principal-scoped through the request's SQLAlchemy session. A specialist cannot use a workspace identifier belonging to another principal. The integration tests exercise these boundaries with separate bearer-token principals.

## Operational boundaries

The local runtime runs synchronously inside the application process and persists checkpoints, but it is not a distributed worker pool. Public multi-user deployment still needs durable queue leases, ownership isolation, shared throttling, cancellation semantics across workers, independent external-result verification and a security review.
