# Companion OS Capability Inventory

**Audit baseline:** `main` at `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5`  
**Scope:** Chat 05 discovery/presentation audit. This inventory records implementation evidence, not public availability or production readiness.

| Capability / surface | Evidence in repository | What is evidenced | Discovery classification |
|---|---|---|---|
| Specialist catalogue | `backend/app/catalog.py` | Eight specialist keys: research, tutor, problem_solver, engineer, debugger, creator, career, reviewer | Internal specialist catalogue; not eight independently verified public products |
| Agent runtime | `backend/app/agent_runtime.py`, `agent_tools.py`, `services.py` | Permission-scoped plans, bounded tools, confirmation, persisted checkpoints and recovery; canonical execution boundary per Chat 00 decision | Shared execution infrastructure; Chat 05 must not implement execution |
| Academy | `backend/app/academy.py`, `academy_content.py`, `academy_workflows.py`, `academy_intelligence.py` | Learning/content/workflow modules and registered routes | Existing workspace capability; public guest exposure not established |
| Engineering Arena | `backend/app/engineering_routes.py`, `engineering_arena.py` | Engineering routes and arena implementation | Existing workspace capability; public exposure not established |
| Knowledge Library | `backend/app/knowledge_library.py` | Upload, bounded extraction/OCR, chunking, lexical retrieval and optional local semantic retrieval | Existing workspace capability; access policy must be checked at API boundary |
| Daily OS | `daily_os_intelligence.py`, `daily_os_ml.py` | Consent-aware activity/learner state and heuristic recommendations | Existing workspace capability; personalized data requires consent and policy |
| Workspaces / Creator Studio | `backend/app/productivity.py` | Workspace/task CRUD, creator drafts/editorial states; external publishing requires explicit confirmation | Existing workspace capability; publishing is a gated action |
| Project Forge | `frontend/src/components/ProjectForgeWorkspace.tsx`, Academy workflow APIs, `backend/tests/test_project_forge.py` | Artifact workflows, sandboxed execution and confirmed GitHub publishing represented in implementation/tests | Implemented surface; public landing exposure and end-to-end availability not established on baseline |
| Character Studio | `backend/app/character_studio/` and frontend component | Character-studio implementation exists | Separate workstream ownership; Chat 05 may only consume approved metadata |
| Intelligence Hub | `backend/app/intelligence_hub.py` | Deterministic recommendations with no side effects; read-only projection of persisted agent plans/executions | Reusable recommendation/status source; not an execution registry |
| Career & Earning | Workspace section/resource surfaces | Career-related surface exists | Do not market as a complete standalone product without further evidence |

## Audit conclusions

1. Existing code offers reusable capability surfaces; workspace navigation labels are not a trustworthy public catalogue.
2. The capability presentation layer must be metadata-driven and distinct from execution.
3. No public capability contract, complete public landing experience, or guest-access policy is established on the audited `main` baseline.
4. Public visibility, guest eligibility, authentication requirements, and executable actions must be separate fields/policies.
5. Only persisted backend task/plan/execution states may be rendered as operational status. Recommendation rank, card loading, or animation is not execution progress.
6. Do not create a parallel executable registry. The canonical registered-capability execution boundary is `backend/app/agent_runtime.py`.

## Evidence limitations

This was a static repository audit. The listed test files were located but not run as part of this inventory. The inventory does not assert production deployment, public exposure, guest authorization, uptime, or end-to-end success.
