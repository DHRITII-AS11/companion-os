# WS-03 Phase 5 — Tool Calling and MCP Integration

**Status:** WS-03 implementation primitives delivered; canonical runtime and module-owner bindings remain integration dependencies.  
**Delivery:** PR #44, branch `feat/landing-ws03-intelligence-gateway`.  
**Contract baseline:** Frozen landing contract v1.0.0.  
**Ownership:** Chat 03 owns the intelligence/orchestration adapters. Chat 00 and existing module teams retain canonical runtime and module business-logic ownership.

## 1. Canonical tool registry view

Implementation: `backend/app/landing/orchestration/tools.py`.

- `ToolRegistry` is an actor-filtered facade over the existing canonical capability catalogue. It stores no tool entries, does not independently register executable tools and does not create a second executor.
- A read-only metadata provider projects each canonical capability into `ToolDescriptor`:
  - identity/version and description;
  - input and output JSON schemas;
  - permission requirements;
  - execution environment;
  - bounded timeout;
  - rate-limit count/window;
  - availability;
  - risk classification;
  - owning Companion module.
- Canonical identity/version must match the metadata projection. Duplicate identities, malformed descriptors, unsupported execution environments and unknown risk tiers fail closed.
- JSON Schema validation intentionally supports a bounded subset (object, array, string, integer, number, boolean, null, enum and basic bounds). Unsupported keywords and oversized/deep schemas are rejected rather than silently ignored.

## 2. Guarded tool execution

`ToolExecutionPipeline` enforces this order:

1. Resolve an actor-visible tool from the canonical registry view.
2. Validate bounded input against the registered input schema.
3. Check server-side permission requirements.
4. Deny A4; enforce injected per-actor/tool rate limiting.
5. Require an available audit sink before side effects.
6. Delegate through the existing `LandingCapabilityService`, which re-resolves the canonical capability, evaluates deterministic policy, consumes exact plan-bound A2/A3 approvals and calls the injected canonical executor.
7. Validate the returned result against the registered output schema and size bound.
8. Append metadata-only audit evidence (actor/task/step/tool/version, argument digest, status/effect digest and duration).

Raw arguments, model prompts, result payloads, bearer credentials and exception text are not written to audit events. A post-execution audit append failure raises `ToolAuditFailureAfterExecution`: the operation may already have happened, so callers must reconcile with canonical idempotency and must not blindly retry. Invalid result schemas are likewise recorded as failed/unknown after the canonical invocation; output validation cannot roll back a side effect.

The descriptor carries timeout metadata. The canonical executor remains responsible for enforcing tool-specific execution deadlines and sandbox isolation; Python cannot safely terminate an arbitrary in-flight side effect. MCP HTTP requests have a bounded transport timeout.

## 3. MCP client support

Implementation: `backend/app/landing/orchestration/mcp.py`.

- Implements an MCP Streamable HTTP JSON-RPC client transport for protocol version `2025-03-26`, including initialize/initialized handshake, protocol/session headers, bounded JSON/SSE response decoding, authentication headers, HTTP/JSON-RPC error handling and session cleanup.
- Server endpoints, tool bindings, resource URI prefixes and prompt names come only from trusted server-side `MCPServerConfig`. Endpoints must be HTTPS; redirects are disabled by the transport.
- Credentials are obtained per principal from an injected auth provider and are never returned or logged. The auth provider owns token acquisition/refresh and secret storage.
- Connection lifecycle is scoped to (principal, server); disconnect and actor cleanup close transports. No guest connections are allowed.
- Tool discovery is filtered to explicit allowlisted names and canonical tool bindings. `invoke_tool` routes through `ToolExecutionPipeline`; the canonical executor then uses the internal `dispatch_from_canonical_executor` hook to make `tools/call`. Thus MCP tools do not bypass canonical policy, risk, approval, rate-limit or audit gates.
- Resource and prompt discovery is bounded and filtered by server allowlists. Reads require an injected actor policy and configured URI/name allowlist.
- No client-supplied endpoint, shell command, stdio process, arbitrary server URL or unlisted tool can be executed.

### Deliberate MCP limitations

- The delivered transport is Streamable HTTP only. A stdio/process transport is not introduced because accepting process commands would create an arbitrary local execution boundary; it requires a separately reviewed, fixed-command sandbox design.
- Authentication is delegated to a trusted token provider. This module does not implement an OAuth authorization server or browser login flow.
- MCP server configuration, credentials, policy, canonical capability entries and executor dispatch must be supplied by Chat 00 / the designated runtime owner. No public MCP management or guest-facing MCP endpoint is exposed.
- The client accepts only the supported bounded schema subset. Servers advertising unsupported schema constructs remain unavailable until an explicit safe mapping is reviewed.

## 4. Companion OS module integration

Chat 03 supplies orchestration adapters and stable metadata boundaries, not module business logic. The `module_owner` field and canonical tool identity associate tools with module-owned implementations. Integration is expected to use the owning module's documented service/API contract:

| Module | Integration boundary |
|---|---|
| Academy | Existing Academy service/API and its request/response schemas |
| Project Forge | Existing project/forge service/API |
| Engineering Lab | Existing engineering-lab service/API |
| Creator Studio | Existing creator-studio service/API |
| Knowledge Hub | Existing Knowledge Library/Hub retrieval and document APIs |
| Daily OS | Existing Daily OS service/API |
| Workspaces | Existing workspace service/API |
| Character Studio | Existing character/asset service/API |

No module table, ORM model, business rule or endpoint implementation is copied into WS-03. Each module owner must provide the canonical capability metadata, permission policy and service adapter. Until supplied and injected, that module tool remains unavailable; the facade does not synthesize a substitute.

## 5. Security and verification boundary

- Model output selects only actor-visible canonical tool identifiers; it does not grant permissions.
- Tool execution remains server-side, permission-gated, risk-gated and plan-bound for A2/A3. A3 requires verified step-up through the existing capability service; A4 is always denied.
- Guest sessions cannot enumerate or invoke MCP servers.
- Audit is mandatory before execution and metadata-only after execution.
- Rate limiter, audit sink, canonical metadata provider, policy and executor are injected dependencies; missing production bindings mean no production tool execution.
- Regression coverage is in `backend/tests/test_landing_tool_mcp.py`: metadata identity/duplication, schema bounds and rejection, permission/rate/A4 denial, audit availability and redaction, post-execution audit failure, output validation, MCP allowlists, guest denial, resource/prompt policy, canonical dispatch binding and connection cleanup.

## 6. Outstanding integration work

1. Chat 00/runtime owner supplies the metadata projection from the canonical capability catalogue, the deterministic access-policy adapter, rate limiter, mandatory audit sink and canonical executor.
2. The canonical executor binds the descriptor timeout/execution environment to the actual sandbox or module service and routes MCP-backed canonical IDs to `dispatch_from_canonical_executor`.
3. Each module owner supplies and reviews its documented API/service contracts and capability descriptors. No module integration is claimed until bound and tested.
4. Chat 00 supplies trusted MCP server allowlist/configuration and auth provider. Chat 06 guest actor support remains excluded from MCP.
5. Chat 07 independently validates cross-workstream integration and security behavior after bindings exist.

**Phase 5 decision:** WS-03-owned registry facade, guarded execution pipeline and allowlisted MCP client primitives are implemented. Live production tool/MCP execution and module integrations are not claimed until the canonical runtime and module-owner bindings above are provided. No merge, deployment or final acceptance is authorized by this phase.
