# Capability Module Relationship Map

**Baseline:** `main` at `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5`

## Logical layers

```text
Public / authenticated experience
        |
        v
Chat 05 capability discovery and presentation
  - curated sections, cards, search, filters
  - metadata projection and recommendation rendering
  - no execution, authorization, or fabricated status
        |
        +---- Chat 02 design primitives / tokens / responsive rules
        +---- Chat 03 intent and recommendation contract
        +---- Chat 06 actor and guest policy
        +---- Chat 01 companion renderer contract
        +---- Chat 04 voice signal contract
        |
        v
Approved capability metadata / read-only projections
        |
        +---- Academy modules and routes
        +---- Engineering Arena routes
        +---- Knowledge Library routes
        +---- Daily OS services
        +---- Productivity / Creator Studio workflows
        +---- Project Forge workflows
        +---- Specialist catalogue
        |
        v
Canonical execution and authorization boundary
  backend/app/agent_runtime.py
        |
        v
Persisted plans, tasks, tool executions and workflow state
```

## Ownership boundaries

| Workstream | Owns | Chat 05 integration rule |
|---|---|---|
| Chat 00 | Shared architecture, contracts, governance | Consume canonical registry/projection contract; no parallel execution registry |
| Chat 01 | 3D Companion | Consume only approved renderer/companion signals |
| Chat 02 | Landing design system | Use its card primitives, tokens, responsive and motion conventions |
| Chat 03 | Intelligence, intent recognition, recommendation signals | Consume approved intent/recommendation and persisted-status projections |
| Chat 04 | Speech/voice processing | Consume approved voice state/signals; do not implement voice processing |
| Chat 06 | Authentication, authorization and guest enforcement | Treat backend policy as authoritative; UI visibility is never enforcement |
| Chat 05 | Capability metadata presentation, discovery IA, cards, filters/search, previews | Does not execute capabilities, grant access, infer user identity, or invent operational states |

## Critical invariants

1. One canonical execution boundary: `backend/app/agent_runtime.py`.
2. Capability discovery is read-only; invoking a capability routes through its existing authorized API/runtime.
3. Recommendation output changes ordering/emphasis, never deletes the complete ecosystem explorer.
4. A capability can be discoverable while execution remains unavailable or requires sign-in; these states must be explicit.
5. Status labels map only to persisted domain states and must be timestamped where appropriate.
6. Cross-workstream interfaces remain adapters until their owning workstream publishes a stable contract.
