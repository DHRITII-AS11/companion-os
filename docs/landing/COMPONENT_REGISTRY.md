# Landing Component Registry

**Phase:** 3 — Repository/Git Governance  
**Contract baseline:** v1.0.0  
**Purpose:** Prevent duplicate implementations and define the approved extension point for each landing capability.

## 1. Reuse-first registry

| Capability | Existing source of truth | Assigned landing extension | Owner | Prohibited duplication |
|---|---|---|---|---|
| Authenticated workspace | `frontend/src/App.tsx` and existing hash routes | Public route shell + explicit workspace entry | WS-02 proposes; WS-00 integrates | Replacing workspace navigation or creating a second workspace shell. |
| API transport | `frontend/src/api.ts` | Typed landing methods and authenticated fetch-stream adapter | WS-00 | A second global API client, token store or ad-hoc auth transport. |
| 3D avatar | `frontend/src/components/Companion3D.tsx`, Three.js, GLTFLoader, AnimationMixer | Landing companion presentation/state adapter and approved asset bundle | WS-01 | A second renderer, parallel avatar lifecycle or duplicate Character Studio. |
| Character asset authoring | Existing Character Studio and `assets/blender/create_companion.py` | Landing asset pipeline additions only when existing export is insufficient | WS-01 | A parallel Blender generator without documented gap and approval. |
| Agent execution | `backend/app/agent_runtime.py`, `agent_tools.py` | Landing orchestration and typed capability adapters | WS-03 | Another independent tool executor or arbitrary model-generated tool dispatch. |
| Model inference | `backend/app/llm.py` and configured provider boundary | Purpose-specific schema-validated model adapter | WS-03 | New provider SDK/runtime without approved requirement. |
| Knowledge retrieval | `backend/app/knowledge_library.py` | Principal-scoped landing retrieval adapter | WS-03 | Duplicate ingestion pipeline or assumed managed vector database. |
| Principal authentication | Existing `auth_routes.py`, `security.py`, principal models | Landing identity resolver and restricted guest-session boundary | WS-06 | New principal token format or exposing master provisioning credentials. |
| Voice | Existing browser speech recognition/synthesis and avatar viseme hooks | Landing voice session/controller and typed speech events | WS-04 | A second avatar renderer or hidden voice-only task state. |
| Capability metadata | Phase 2 schemas and server-side trusted registry target | Capability card view-model and UI | WS-03 owns server authority; WS-05 owns presentation | Client-defined permissions, client-side authorization or duplicate policy registry. |
| Task/event state | Phase 2 task/event schemas and future server persistence | Typed frontend reducer/stream adapter | WS-00 owns shared contracts; WS-07 validates; WS-02 consumes | Client-authoritative task state or unsequenced duplicate event system. |
| Guest access | Phase 2 identity contract; current main has no landing guest session implementation | Backend guest session lifecycle + guest UI state | WS-06 | Treating missing auth as guest or reusing master credentials. |

## 2. Extension protocol

Before adding a new component:
1. Search this registry and repository for an existing source of truth.
2. State the missing requirement that existing code cannot satisfy.
3. Prefer an adapter, wrapper, typed interface or isolated extension.
4. Define owner, input/output schema, lifecycle, failure behavior and tests.
5. Record a decision if the extension changes a shared boundary.
6. Add conformance tests against Phase 2 contract v1.0.0.

## 3. Integration ownership

- WS-00 owns central route mounting, shared API integration, landing gateway and cross-cutting contracts.
- Specialized workstreams own only their assigned adapters and user-facing modules.
- WS-07 owns end-to-end conformance evidence, not implementation of other workstreams.
- Shared existing platform services remain the source of truth until a separately reviewed migration is accepted.

## 4. Registry maintenance

Every new landing component must be added with: stable component ID, source path, owner, contract version, dependencies, public interface, tests and lifecycle status. A component is not considered reusable merely because a similar name exists; its behavior and acceptance evidence must be inspected.
