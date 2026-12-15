# Capability Maturity Matrix

**Baseline:** `main` at `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5`

Ratings describe repository evidence only. They are not release approvals.

| Surface | Code evidence | API / workflow evidence | UI evidence | Tests located | Public discovery | Guest policy | Safe card claim today |
|---|---|---|---|---|---|---|---|
| Specialist catalogue | Yes: `backend/app/catalog.py` | Catalogue/runtime integration exists | Agent console exists | Agent plan/runtime tests | Not established | Not established | “Specialist roles available within the workspace” only when authenticated surface is used |
| Agent runtime | Yes: `backend/app/agent_runtime.py` | Plans, bounded tools, checkpoints, confirmation | `AgentExecutionConsole.tsx` | `test_agent_plans.py`, `test_agent_runtime_reliability.py`, WS-3 E2E | Not a standalone product | Runtime authorization governs actions | “Agent workflows” without implying every tool is available |
| Academy | Yes | Routes registered; learning/workflow modules | Existing workspace surfaces | `test_academy*.py` | Not established | Existing route policy applies | “Learning and guided workflows” |
| Engineering Arena | Yes | Routes registered | Existing workspace surface | Test coverage requires targeted verification | Not established | Existing route policy applies | “Engineering practice/workflows” |
| Knowledge Library | Yes | Upload/retrieval implementation | Knowledge Library UI | `test_knowledge_library.py` | Not established | Existing route policy applies | “Organize and retrieve your knowledge” |
| Daily OS | Yes | Activity/learner-state and recommendations | Workspace surfaces | `test_daily_os_*.py` | Not established | Consent and actor policy required | “Daily planning and learning insights” |
| Creator Studio | Yes | Draft lifecycle; confirmed publishing | Creator UI | `test_workstream4_companion_voice_creator.py`, WS-4 E2E | Not established | Publishing confirmation required | “Create and manage drafts”; never imply auto-publishing |
| Project Forge | Yes | Artifact/sandbox/publish workflows represented | `ProjectForgeWorkspace.tsx` | `test_project_forge.py` | Not established on baseline | Action-level confirmation required | “Project-building workspace”; avoid claims of public availability |
| Character Studio | Yes | Separate module | Frontend component | Needs owner-led validation | Not established | Existing access policy | Defer product claims to owning workstream |
| Intelligence Hub | Yes | Deterministic recommendations; read-only agent projection | Workspace surface | Needs targeted verification | Not established | Personal data policy applies | “Recommendations and activity overview”; no execution claims |
| Career & Earning | Partial surface | No complete standalone product established | Workspace section/resources | Not established | Not established | Not established | Do not list as standalone product until verified |

## Maturity dimensions

- **Implemented:** source code exists.
- **Integrated:** routes/workflows connect to the application.
- **User-facing:** a UI surface exists.
- **Tested:** relevant tests were actually executed and passed. Test-file presence alone is not enough.
- **Publicly discoverable:** approved public catalogue metadata and route exist.
- **Guest eligible:** Chat 06 policy explicitly permits the relevant read-only or action scope.
- **Production ready:** release, security, observability and operational evidence exist.

## Release rule

A card may be promoted only when its metadata is backed by implementation evidence and the required API/access contract. Unknown dimensions remain `unknown`/false, not inferred as true. Do not expose unavailable capabilities as active or imply that a preview is executable.
