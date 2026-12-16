# WS-03 Phase 3 — Component and Repository Ownership

**Workstream:** Chat 03 — AI Intelligence and Agent Orchestration  
**Phase:** 3 — Component ownership and repository mapping  
**Contract baseline:** Phase 2 v1.0.0, frozen at `3632a55ceac6a88bedc436af09754bc01b23c719`  
**Implementation branch:** `feat/landing-ws03-intelligence-gateway`  
**Pull request:** #44 (draft; open; unmerged)

## 1. Phase 3 outcome

Phase 3 assigns a single accountable owner, repository boundary, branch and integration interface to WS-03. It does not revise the frozen contracts, grant WS-03 authority over shared application composition, or authorize merge/deployment.

Chat 03 owns the AI intelligence and task-orchestration implementation surface listed below. Existing Phase 1 implementation remains on the same feature branch; this phase records its durable ownership boundary so later implementation and integration do not duplicate other workstreams.

## 2. Owned repository paths

### Production code — Chat 03 exclusive implementation ownership

- `backend/app/landing/__init__.py`
- `backend/app/landing/intelligence/**`
  - Model adapter and gateway.
  - Purpose-specific model policy/schema handling.
  - Authorized context assembly, retrieval and provenance.
- `backend/app/landing/orchestration/**`
  - Task/conversation orchestration and persistence services.
  - Capability-policy integration seam.
  - Landing router implementation (router module only; not central registration).
  - Task recovery service.

### Tests — Chat 03 ownership

- `backend/tests/test_landing_intelligence_gateway.py`
- `backend/tests/test_landing_model_adapter.py`
- `backend/tests/test_landing_capability_seam.py`
- `backend/tests/test_landing_task_recovery.py`
- Additional WS-03-specific tests may be added under `backend/tests/test_landing_*.py` when they exercise only the owned intelligence/orchestration surface.

### Documentation — Chat 03 ownership

- `docs/landing/WS03_PHASE1_IMPLEMENTATION_PLAN.md`
- `docs/landing/WS03_STATUS_AND_OWNERSHIP.md`
- `docs/landing/WS03_PHASE3_OWNERSHIP.md` (this register)
- WS-03-specific AI security, evaluation, integration and operational notes added under `docs/landing/`.

Ownership of these paths means responsibility for implementation and maintenance; it does not override repository-wide review, security or release controls.

## 3. Protected and externally owned paths

Chat 03 must not independently modify the following as part of its normal delivery:

| Path / surface | Accountable owner | WS-03 integration rule |
|---|---|---|
| `backend/app/main.py` and central FastAPI composition/lifespan | Chat 00 | Supply router and recovery callable; Chat 00 performs registration and startup wiring. |
| Guest identity/session issuance, resolver and auth core | Chat 06 | Consume trusted actor context; fail closed until the resolver is supplied. |
| Global capability registry, canonical executor and global policy authority | Chat 00 / designated existing runtime owner | Integrate through an approved typed seam; never create a competing registry or executor. |
| Shared `backend/app/llm.py` transport | Shared LLM owner / Chat 00 coordination | Reuse existing JSON adapter; request coordinated transport changes rather than silently changing shared behavior. |
| Global database models, Alembic migration chain and retention policy | Chat 00 / database owner | Reuse approved persistence seam; no independent schema or migration changes. |
| Landing UI, client state and browser transport | Chat 02 | Publish and consume the v1.0.0 API/SSE contract; no frontend implementation in WS-03. |
| 3D renderer/avatar and presentation state | Chat 01 | Consume server-owned state projection; no renderer changes in WS-03. |
| Voice/audio session lifecycle and retention | Chat 04 | Integrate through task/session contracts; no voice ownership in WS-03. |
| Capability-card presentation/discovery UI | Chat 05 | Expose only safe server-filtered metadata through the approved interface. |
| Cross-workstream conformance, release QA and final acceptance | Chat 07 / Chat 00 | Provide evidence and fix WS-03 defects; do not self-certify independent acceptance. |

A shared-file change requires explicit coordination with that file's owner before implementation. No ownership assignment here is permission to bypass that rule.

## 4. Branch and pull-request policy

- All WS-03 changes are committed to `feat/landing-ws03-intelligence-gateway`.
- The branch is based on `docs/landing-phase2-contracts`, whose v1.0.0 contract baseline is frozen.
- WS-03 changes are submitted through PR #44; do not push WS-03 work to `main`, the contract branch, or another workstream's feature branch.
- Keep PR #44 draft until implementation and cross-workstream integration gates are resolved.
- Every meaningful code change requires relevant regression tests and exact-head push and pull-request CI evidence.
- A later phase may add a new WS-03-owned branch/PR only when a distinct implementation boundary or integration dependency requires it; it must not fork the contract baseline.

## 5. Integration interfaces and hand-offs

| Interface | WS-03 deliverable | Receiving owner |
|---|---|---|
| Intelligence router | Versioned router module and contract-conformant endpoints | Chat 00 for registration; Chat 02 for client consumption |
| Startup recovery | `recover_pending_tasks(process_task=...)` callable and bounded recovery behavior | Chat 00 for lifespan invocation |
| Actor context | Typed trusted actor input; no client-selected owner or guest inference | Chat 06 supplies guest/session resolver |
| Capability execution | Typed, fail-closed seam; no second registry/executor | Chat 00 / canonical runtime owner supplies bindings |
| Capability metadata | Safe server-side projection, no authorization implied by visibility | Chat 05 consumes for cards |
| Model transport | Adapter over existing `app.llm.complete_json` | Shared LLM owner / Chat 00 |
| Contract and integration evidence | Tests, schemas/fixtures and documented limitations | Chat 07 independent validation |

## 6. Non-negotiable implementation constraints

1. Phase 2 v1.0.0 remains authoritative. Any incompatible change requires a documented, versioned contract change request; no silent fork.
2. Model output and retrieved content are untrusted data. Only deterministic server-side policy can authorize execution.
3. Retrieval authorization is enforced before protected content is loaded into model context; private memory remains excluded by default.
4. Guest identity is never inferred from missing authentication. Until Chat 06 integration exists, unsupported guest access remains denied.
5. A2/A3 actions remain fail-closed behind the approved policy and exact plan-bound approval contract; A3 additionally requires accepted step-up authentication. A4 is always denied.
6. No model summary is treated as proof of a side effect; outcomes require canonical result and verification evidence.
7. Task snapshots and persisted event sequence are authoritative; SSE is a replayable projection.
8. No duplicate capability registry, approval authority, worker scheduler, identity resolver or provider client is introduced.

## 7. Phase 3 completion checklist

- [x] WS-03 accountable owner and component scope recorded.
- [x] Exact production-code, test and documentation paths enumerated.
- [x] Branch and PR delivery policy recorded.
- [x] Protected shared paths and their owners recorded.
- [x] Integration interfaces and receiving workstreams recorded.
- [x] Frozen v1.0.0 contract dependency and change-control rule recorded.
- [x] Explicit non-duplication and fail-closed constraints recorded.
- [ ] Cross-workstream integration wiring — later implementation/integration phase; not a Phase 3 ownership deliverable.
- [ ] Independent QA and final acceptance — deferred until all workstreams complete implementation, per project instruction.

**Decision:** WS-03 Phase 3 ownership and repository mapping is complete. This records ownership only; it does not claim Phase 4 implementation, full project integration, CI acceptance, merge or production readiness.
