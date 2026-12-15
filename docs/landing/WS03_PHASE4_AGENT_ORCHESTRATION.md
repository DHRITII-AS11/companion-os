# WS-03 Phase 4 — Agent Intelligence and Orchestration

**Status:** Implementation primitives added; runtime composition and independent acceptance remain open.  
**Delivery:** PR #44, branch `feat/landing-ws03-intelligence-gateway`.  
**Scope:** Phase 4 from Chat 03's 14-phase charter: agent identity/configuration, lifecycle, sequential/parallel coordination, delegation dependencies, bounded retries, shared task state, conflict reporting, recovery checkpoints, cancellation, and human approval gates.

## Implementation

- `backend/app/landing/orchestration/agents.py` provides typed agent descriptors, plan steps, authorization, approval and runner protocols.
- A bounded DAG scheduler validates identities, versions, inputs, duplicate IDs, missing dependencies and cycles before invoking an agent.
- Independent ready steps may run concurrently (maximum four); dependency-bound steps run only after verified predecessors complete.
- Agent policy is evaluated server-side. A2 requires a plan-bound one-time approval; A3 additionally requires verified step-up; A4 is denied.
- Retries are limited to explicitly retryable failures and descriptor limits. Exceptions with unknown side-effect outcomes are not retried.
- Every result must be schema-shaped JSON within size bounds and explicitly verified before it can be marked completed.
- Dependency outputs are scoped to declared parents. Shared-state patches are merged conservatively; conflicting writes are surfaced and never silently overwritten.
- Cancellation is checked between steps/waves and before retry attempts.
- A mandatory checkpoint callback persists the initial plan and each wave/final snapshot. A checkpoint failure propagates and halts subsequent waves.

## Deliberate boundaries

- The runner, catalog, policy, approval consumer and checkpoint persistence are injected. No second capability registry, tool executor, or authentication system is introduced.
- The runner must invoke tools only through the canonical capability seam and enforce each descriptor's tool permissions.
- This commit adds the orchestration engine and tests; it does not wire it into the API task worker because the canonical agent catalog/runtime bindings and Chat 00 composition-root integration are not yet supplied.
- The existing landing task API remains suggestion-only; it does not claim to execute agent workflows.
- Durable checkpoints are guaranteed only by a production callback that writes task state with the repository's compare-and-swap semantics. In-memory test callbacks are not production persistence.

## Validation

Tests cover sequential dependencies, parallel-ready steps, invalid/cyclic DAG rejection, approval and step-up gates, A4 denial, bounded retries, uncertain-outcome non-retry, verification, state conflicts, cancellation and checkpoint failure. Exact-head push and PR CI are required before this phase can be reported CI-green.
