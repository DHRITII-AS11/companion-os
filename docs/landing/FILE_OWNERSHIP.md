# Landing File and Component Ownership

**Phase:** 3 — Repository/Git Governance  
**Contract baseline:** v1.0.0  
**Rule:** One primary owner per file/component. Ownership grants responsibility for implementation and tests; it does not grant authority to change shared contracts or another workstream's files.

## 1. Workstream ownership register

| ID | Accountable chat | Primary scope | Owned landing paths (new files by default) | Explicit exclusions |
|---|---|---|---|---|
| WS-01 | Chat 01 — 3D Companion | Avatar asset pipeline, GLB manifest, animation/viseme integration, companion presentation adapter | `frontend/src/landing/companion3d/**`, `assets/landing-companion/**`, `docs/landing/workstreams/ws01/**` | Shared `Companion3D.tsx`, global renderer configuration, voice transport and API contracts require Chat 00 coordination before edits. |
| WS-02 | Chat 02 — Landing UI | Public landing shell, layout, responsive sections, interaction surfaces and visual system integration | `frontend/src/landing/ui/**`, `frontend/src/styles/landing/**`, `docs/landing/workstreams/ws02/**` | Existing authenticated workspace `frontend/src/App.tsx`, central API transport, auth and shared router mount are protected shared surfaces. |
| WS-03 | Chat 03 — AI Intelligence | Landing orchestration adapters, planner/model interface integration, retrieval adapters and result synthesis | `backend/app/landing/intelligence/**`, `backend/app/landing/orchestration/**`, `docs/landing/workstreams/ws03/**` | Existing `agent_runtime.py`, `agent_tools.py`, `llm.py`, `knowledge_library.py` and policy/approval core are reused; edits require Chat 00 coordination and tests. |
| WS-04 | Chat 04 — Voice | Voice session, speech input/output adapter, voice UI and companion speech event bridge | `frontend/src/landing/voice/**`, `backend/app/landing/voice/**`, `docs/landing/workstreams/ws04/**` | Does not own the 3D renderer, shared event schema, session/auth core or task-state authority. |
| WS-05 | Chat 05 — Dynamic Capability Cards | Capability discovery presentation, typed card rendering, status and action affordances | `frontend/src/landing/capabilities/**`, `docs/landing/workstreams/ws05/**` | Does not own backend capability registry/policy or authorization decisions; UI visibility is never authority. |
| WS-06 | Chat 06 — Guest/Auth | Guest session lifecycle, landing identity adapter, guest/principal session UX and auth acceptance | `backend/app/landing/identity/**`, `frontend/src/landing/session/**`, `docs/landing/workstreams/ws06/**` | Existing principal auth/security routes, master provisioning credential, principal token semantics and shared auth models are protected; changes require Chat 00 security review. |
| WS-07 | Chat 07 — Integration/QA | Cross-workstream conformance, end-to-end/browser, accessibility, regression and integration harness | `tests/landing/**`, `frontend/tests/landing/**`, `docs/landing/workstreams/ws07/**` | Does not independently rewrite application implementation or alter contracts to fit an implementation. CI workflow edits require Chat 00 coordination. |
| WS-00 | Chat 00 — Master Control | Architecture, shared contracts, cross-cutting gateway, integration coordination, governance and final acceptance | `docs/landing/**`, `backend/app/landing/gateway/**`, `backend/app/landing/contracts/**`, shared route registration/mounting and approved cross-cutting integration files | Must not duplicate a specialized workstream implementation. |

**Path convention:** the listed directories are ownership boundaries for new landing-specific modules. Where a directory does not yet exist, it is an assigned future path, not a claim that code already exists there.

## 2. Protected shared surfaces

The following existing files are shared integration points. No workstream may modify them independently or in parallel.

| Shared surface | Primary coordinator | Required coordination |
|---|---|---|
| `frontend/src/App.tsx` and root route mounting | WS-00 | WS-02 proposes; WS-00 coordinates route integration and workspace regression. |
| `frontend/src/api.ts` | WS-00 | WS-02/03/04/05/06 submit transport needs; one coordinated change only. |
| `frontend/src/components/Companion3D.tsx` | WS-00 + WS-01 | WS-01 owns avatar-specific changes; WS-00 reviews shared consumer compatibility. |
| `backend/app/main.py` and router registration | WS-00 | Each backend workstream supplies router; WS-00 owns central mounting. |
| `backend/app/auth_routes.py`, `security.py`, auth models | WS-06 + WS-00 | WS-06 authors identity changes; WS-00 security/integration approval required. |
| `backend/app/agent_runtime.py`, `agent_tools.py`, `llm.py`, `knowledge_library.py` | WS-03 + WS-00 | Extend through adapters; no duplicate engines or uncoordinated core edits. |
| Database models and Alembic migrations | WS-00 coordinator; relevant domain owner authors | One migration owner per PR; migration ordering and SQLite/PostgreSQL parity required. |
| `.github/workflows/**`, CI and repository policy | WS-00 | WS-07 proposes tests; WS-00 coordinates workflow changes. |
| Normative Phase 2 schemas and contract docs | WS-00 | Change only through versioned contract change control. |

## 3. File ownership rules

1. Ownership is assigned before implementation starts.
2. A PR may modify files in one workstream's owned paths. Cross-boundary changes must be listed explicitly in the PR and coordinated before editing.
3. No two active PRs may independently own the same file. If overlap is unavoidable, pause one PR and nominate a single integration owner.
4. Existing Companion OS modules are reused through stable interfaces; ownership of a new adapter does not imply ownership of the underlying shared service.
5. Tests for a component are owned by its workstream; cross-workstream acceptance suites are owned by WS-07.
6. Shared schemas, route registration, migrations and CI have a single integration coordinator (WS-00).
7. Any ownership change is recorded here before the affected work begins.

## 4. Conflict escalation

When two workstreams need the same shared file:
- Stop parallel edits to that file.
- Record the requested change, reason and affected contracts in the PR.
- Chat 00 assigns a single implementing owner and integration sequence.
- Other workstreams consume the resulting interface rather than copying the implementation.
- Add regression tests for all existing consumers before acceptance.

## 5. Status

This is the canonical landing ownership map. It assigns logical workstream responsibility; GitHub CODEOWNERS/reviewer enforcement remains unconfigured pending verified distinct GitHub reviewer identities and repository administrator access.
