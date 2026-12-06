# Companion Intelligence Hub — Implementation Notes

## Scope

This release adds a cross-module intelligence foundation to the existing Companion OS codebase. It composes existing records and adds a small set of typed resource namespaces; it does not replace existing Academy, Agent Runtime, Project Forge, Memory Manager, or Engineering Arena domain logic.

## Delivered capabilities

1. **Unified context retrieval** — `/api/v1/intelligence/context` returns bounded, source-attributed memory, workspace records, recent conversations, and workflows. Companion chat now retrieves relevant project/task/goal/learning records alongside saved memories.
2. **Memory provenance metadata** — `PUT /api/v1/intelligence/memory/{memory_id}/metadata` stores confidence, source, verification/review dates, supersession reference, and note separately from the legacy memory row. This avoids a destructive schema migration while preserving the original memory API.
3. **Agent execution observability** — `/api/v1/intelligence/agents/operations` reports persisted agent plan statuses and recent recorded tool failures. It is read-only; existing tool allowlists, approval gates, and execution rules remain authoritative.
4. **Knowledge graph foundation** — node upsert, edge creation with endpoint validation, and graph retrieval are available under `/api/v1/intelligence/knowledge-graph`. The graph is not automatically populated from every Academy course yet.
5. **Adaptive learning evidence** — record scores through `/api/v1/intelligence/learning/evidence`; retrieve a transparent heuristic plan from `/api/v1/intelligence/learning/adaptive-plan`. It uses up to five latest recorded scores per skill and labels confidence according to sample count.
6. **Project artifact linking** — attach and list design, implementation, test, documentation, and other artifacts against an existing project resource.
7. **Explainable next-action recommendations** — `/api/v1/intelligence/recommendations` surfaces due reminder, low-score practice, and in-progress workflow suggestions. It does not execute actions.
8. **Operations health** — `/api/v1/intelligence/operations/health` checks database reachability and reports selected intelligence record counts.
9. **Logical backup export** — `/api/v1/intelligence/operations/export` exports resources, memories, conversations, and workflows while excluding dedicated integration-secret/OAuth/payment-event resource namespaces. It is a logical JSON export, not a database restore image; treat it as sensitive personal data.
10. **Frontend integration and request resilience** — a new Intelligence Hub navigation page exposes context, learning recommendations, graph inventory, agent telemetry, and health. The API client now adds request correlation IDs, bounded request timeouts, and clearer network errors. Backend responses echo `X-Request-ID`.

## New API routes

- `GET /api/v1/intelligence/context`
- `PUT /api/v1/intelligence/memory/{memory_id}/metadata`
- `POST /api/v1/intelligence/knowledge-graph/nodes`
- `POST /api/v1/intelligence/knowledge-graph/edges`
- `GET /api/v1/intelligence/knowledge-graph`
- `POST /api/v1/intelligence/learning/evidence`
- `GET /api/v1/intelligence/learning/adaptive-plan`
- `POST /api/v1/intelligence/projects/{project_id}/artifacts`
- `GET /api/v1/intelligence/projects/{project_id}/artifacts`
- `GET /api/v1/intelligence/agents/operations`
- `GET /api/v1/intelligence/recommendations`
- `GET /api/v1/intelligence/operations/health`
- `GET /api/v1/intelligence/operations/export`

All routes use the principal-aware access dependency. Resource-backed intelligence records remain in the same database and inherit owner scoping, request validation and secret-field rejection where generic resource APIs are used.

## Data and algorithm boundaries

- Memory confidence/provenance is stored in `memory_metadata` resources; the existing `Memory` schema and current memory clients remain compatible.
- Knowledge graph records use `knowledge_graph_node` and `knowledge_graph_edge` resource types.
- Learning evidence uses `learning_evidence` records. The average of up to five recent scores is a prioritization heuristic, not a validated mastery or retention model.
- Project artifacts use `project_artifact` records with a project ID reference. This release does not claim to execute Git, run CI, deploy projects, or inspect remote repositories.
- Cross-module retrieval is bounded to recent selected resource types and ranks by lexical token overlap. It is deterministic, explainable, and not semantic retrieval across all project files.
- Recommendations are suggestions only. No autonomous external action is performed.
- Agent observability reports existing persisted state; it does not introduce unrestricted multi-agent parallel execution.
- The backup export omits dedicated secret namespaces but may contain personal messages, project notes, and other sensitive user content. Protect the exported file.

## Reliability changes

- Scheduler failures now emit exception stack traces through the `companion.scheduler` logger rather than being silently swallowed.
- Every HTTP response passing through the security middleware includes an `X-Request-ID` correlation header. A caller-provided ID is bounded to 80 characters; otherwise a UUID is generated.
- Frontend API requests have a 25-second default timeout and distinguish network reachability errors from HTTP API errors.

## Verification

Backend verification command:

```bash
cd backend
pytest -q
python -m compileall -q app tests
```

The repository-wide CI checkpoint at commit `37eb451d262d3553b2406d69adc36343a6e21758` reported **232 backend tests passed**, **5 SQLite migration tests passed**, PostgreSQL migration integration passed and the frontend production build passed. Later platform-completion changes are re-verified by their own CI runs. Target-machine browser/runtime tests remain separate.

## Remaining platform work and release boundaries

- Build graph ingestion from Academy concepts/prerequisites and project dependencies, preserving source provenance and deduplicating nodes/edges.
- Add controlled dynamic replanning and structured validation to agent workflows while retaining user approval for consequential writes.
- Implement durable background jobs with leases, retries, dead-letter handling and multi-worker-safe scheduling before horizontal worker scaling.
- Add end-to-end browser tests, accessibility checks, visual QA and target-runtime integration tests.
- Add Git repository operations, CI/CD execution, real project diagnostics and deployment adapters only behind explicit permissions and confirmation.
- Run the actual Docker, Blender, FFmpeg, TTS and optional alignment workflows on supported target machines.
- Validate external OAuth/payment providers with configured credentials and provider test/private accounts.
- Complete encrypted backup storage, isolated restore drills, monitoring/alerting and independent security/accessibility assessment.
- The current heuristic learning averages and per-principal assessment baseline remain experimental; predictive validity requires real longitudinal outcomes.
