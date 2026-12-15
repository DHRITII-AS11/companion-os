# Chat 05 — Capability Discovery Architecture

**Phase:** 1 — Architecture  
**Status:** Architecture proposal implemented as documentation; cross-workstream contracts are integration dependencies to resolve during final approval.  
**Baseline:** capability audit at `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5`.

## 1. Architectural objective

Provide a capability discovery and presentation layer that transforms approved capability metadata and read-only intelligence projections into a coherent public/authenticated discovery experience. It must not define executable capabilities, authorize users, or run workflows.

## 2. Logical components

1. **Capability metadata adapter** — consumes the canonical capability metadata source owned by Chat 00 / Chat 03. It normalizes approved fields into a Chat 05 presentation view model. It must not become a second source of truth.
2. **Exposure and access filter** — applies server-provided visibility/access metadata to discovery responses. Backend authorization remains authoritative; this filter is not an authorization boundary.
3. **Capability catalogue projection** — returns eligible public/authenticated card metadata, category/facet information, maturity and destination references.
4. **Intent recommendation adapter** — accepts the approved Chat 03 intent/recommendation result and reorders/highlights cards. If the contract is absent or invalid, use neutral curated ordering; never infer intent from sensitive data.
5. **Ecosystem explorer** — retains every eligible discoverable capability irrespective of recommendation output.
6. **Card presentation layer** — renders metadata, previews and explicit access/availability states using Chat 02 primitives.
7. **Status projection adapter** — consumes read-only persisted task/plan/execution projections. It never creates status or progress.
8. **Search/filter layer** — queries the catalogue projection, not runtime internals.

## 3. Data flow

```text
Canonical capability metadata (Chat 00 / Chat 03)
             |
             v
      Chat 05 metadata adapter
             |
      exposure/access projection <---- Chat 06 policy fields
             |
       catalogue view model
          /        \
         v          v
  curated sections  ecosystem explorer
         ^
         |
  Chat 03 recommendation adapter
  (ranking/highlights only)

Existing module routes/runtime <--- user explicitly navigates/invokes
             |
             v
Existing backend authorization + canonical agent_runtime
             |
             v
Persisted task/plan/execution state
             |
             v
Read-only status projection ---> card status badge
```

## 4. Proposed presentation view model

This is a Chat 05 adapter/view-model shape, not a competing canonical registry schema.

| Field | Type | Rule |
|---|---|---|
| `id` | string | Stable non-secret presentation ID supplied by approved metadata |
| `title`, `summary` | string | Curated, evidence-backed copy |
| `category`, `tags` | string/list | Controlled browse taxonomy |
| `maturity` | enum/object | Preserve unknown/incomplete dimensions |
| `visibility` | enum | Public/authenticated/internal; fail closed when absent |
| `accessRequirement` | enum/object | Display requirement only; backend enforces |
| `preview` | object/null | Safe read-only preview reference |
| `availability` | enum | Backend-provided state; unknown is unavailable |
| `destination` | route reference/null | Existing approved route only |
| `intentHints` | string/list | Recommendation relevance only |
| `status` | object/null | Persisted source ID, domain state and timestamp |
| `confirmationRequired` | boolean | Presentation hint; backend confirmation remains mandatory |

## 5. Architectural invariants

- No duplicate executable registry.
- No capability invocation from card rendering or recommendation generation.
- No authorization decisions based on client-side visibility.
- Unknown visibility/access/availability fails closed.
- Recommendations affect ordering and visual emphasis only; they never remove eligible catalogue entries.
- Status badges require persisted domain state and source timestamp.
- Deep links resolve only to existing routes; unavailable routes render a disabled/unavailable state.
- Anonymous responses must omit internal metadata and private capability details.
- User intent and preference data are minimized, consent-aware, and never treated as authorization.
- Every card remains keyboard-operable and screen-reader understandable.

## 6. Failure behavior

| Failure | Required behavior |
|---|---|
| Metadata source unavailable | Render safe empty/error state; do not synthesize cards |
| Unknown visibility/access | Omit from anonymous catalogue; authenticated policy still enforced server-side |
| Intent adapter unavailable | Render neutral featured ordering and complete explorer |
| Status source unavailable | Omit status badge; do not show “running” or fake progress |
| Destination route missing | Mark unavailable and suppress action |
| Preview unavailable | Fall back to static metadata-only details |
| Malformed metadata | Reject invalid record; emit diagnostics without leaking private data |

## 7. Integration contracts still external

- Chat 00: canonical metadata source, identifier stability, registry projection and ownership.
- Chat 02: card primitives, tokens, responsive breakpoints and reduced-motion conventions.
- Chat 03: intent/recommendation schema and read-only status projection.
- Chat 06: actor class, guest visibility/preview policy and server-side authorization.
- Chat 01 / Chat 04: approved companion and voice signals only.

Until each contract is published, Chat 05 uses typed local adapters with no assumptions about external field names. No placeholder backend endpoint or fabricated event contract is to be merged as if canonical.

## 8. Phase 1 exit criteria

- Component boundaries and ownership are documented.
- Data flow and fail-closed behavior are explicit.
- Presentation view model is separated from canonical metadata/execution schema.
- Security, recommendation, status and accessibility invariants are documented.
- Downstream phases can implement against adapters without duplicating other workstreams.


## 9. Request / response boundary (consumer contract)

The following is a **logical contract for the Chat 05 adapter**, not a claim that a backend endpoint already exists. The concrete URL and wire field names must be mapped only after Chat 00 publishes the canonical metadata endpoint.

### Catalogue query

| Input | Meaning | Constraint |
|---|---|---|
| `audience` | public or authenticated presentation context | Derived from trusted server/session context; never accepted as authorization proof |
| `category` | Optional category facet | Allowlisted taxonomy value |
| `query` | Optional text search | Length-limited; escaped and treated as data |
| `tags` | Optional tag filters | Allowlisted tags |
| `cursor` | Pagination cursor | Opaque, server-generated |
| `limit` | Page size | Server-capped |

### Catalogue response

```ts
type CatalogueResponse = {
  items: CapabilityProjection[];
  nextCursor: string | null;
  generatedAt: string;
};

type CapabilityProjection = {
  id: string;
  title: string;
  summary: string;
  category: string;
  tags: string[];
  visibility: "public" | "authenticated" | "internal";
  accessRequirement: "guest" | "authenticated" | "role" | "consent" | "unknown";
  availability: "available" | "limited" | "unavailable";
  maturity: {
    implemented: boolean | "unknown";
    integrated: boolean | "unknown";
    tested: boolean | "unknown";
    publiclyDiscoverable: boolean | "unknown";
    guestEligible: boolean | "unknown";
  };
  destination: string | null;
  previewAvailable: boolean;
  confirmationRequired: boolean;
  intentHints: string[];
  status: { sourceId: string; state: string; updatedAt: string } | null;
};
```

### Error semantics

- `401`: authenticated catalogue requested without a valid session; public catalogue remains separate.
- `403`: actor is not permitted to see a requested projection; do not retry with broader privileges.
- `404`: unknown capability identifier or intentionally non-discoverable resource; avoid revealing internal existence.
- `429`: rate limited; preserve current safe UI state and expose retry guidance.
- `5xx` / network failure: show catalogue unavailable; never fall back to invented or hard-coded capability entries.

The catalogue endpoint is read-only. Invocations use the existing destination/API and its normal authorization and confirmation requirements.

## 10. Interaction sequence

```text
Visitor -> Landing UI: open capability explorer
Landing UI -> Catalogue adapter: request catalogue page
Catalogue adapter -> Canonical metadata projection: read eligible metadata
Canonical projection -> Policy layer: apply actor/visibility policy
Policy layer -> Catalogue adapter: approved projection only
Catalogue adapter -> Landing UI: normalized card models
Landing UI -> Chat 03 adapter: optional intent recommendation request
Chat 03 adapter -> Landing UI: ranking/highlight identifiers
Landing UI -> Explorer: highlight/reorder matching cards; retain all eligible cards
Visitor -> Card: select preview or destination
Landing UI -> Existing module route: navigate
Existing module API -> Authorization/runtime: authorize and process action
```

No recommendation, preview, or card-selection request invokes an agent or external side effect.

## 11. State model

### Card availability state

```text
UNKNOWN -> UNAVAILABLE (fail closed)
AVAILABLE -> LIMITED
AVAILABLE -> UNAVAILABLE
LIMITED -> AVAILABLE
LIMITED -> UNAVAILABLE
UNAVAILABLE -> AVAILABLE (only from fresh server projection)
```

A client cannot transition availability to `available`. It can only render the latest validated server projection.

### Card action state

```text
DISCOVERABLE
  |-- previewAvailable --> PREVIEWABLE
  |-- authenticated requirement --> SIGN_IN_REQUIRED
  |-- unavailable --> DISABLED
  |-- destination present + available --> NAVIGABLE
  |-- action requires confirmation --> CONFIRMATION_GATE (inside owning module)
```

Chat 05 does not implement the confirmation gate or change its outcome; the owning module/backend enforces it.

### Recommendation state

```text
NO_INTENT / ADAPTER_ERROR -> NEUTRAL_ORDER
VALID_RECOMMENDATION -> HIGHLIGHTED_ORDER + COMPLETE_EXPLORER
```

Recommendation output is a ranking overlay. It must not mutate catalogue eligibility or the full explorer set.

## 12. Security and privacy threat model

| Threat | Control | Enforcement owner |
|---|---|---|
| Client edits card visibility or destination | Treat client state as presentation only; validate route and actor on server | Backend / Chat 06 |
| Internal capability metadata leaks to guest | Server-side audience filtering; omit unknown/private records | Chat 00 / Chat 06 |
| Forged recommendation IDs | Intersect recommendation IDs with already-authorized catalogue IDs | Chat 05 adapter |
| Recommendation used to trigger execution | Recommendation endpoint is read-only; explicit navigation to existing module only | Chat 03 / owning module |
| Fake status/progress | Accept status only from persisted state projection with source ID and timestamp | Chat 03 / owning module |
| Stale availability | Timestamped server projection; fail closed on invalid/stale state per API policy | Chat 00 / Chat 06 |
| Search input injection | Parameterized server query, length limits, output encoding | Catalogue API owner |
| Private user intent exposed in telemetry | Minimize/aggregate logs; exclude raw sensitive prompt text by default | Chat 03 / platform |
| External side effect from preview | Preview endpoints are read-only and side-effect-free | Owning module |
| Duplicate execution boundary | All invocation continues through canonical `agent_runtime.py` and owning APIs | Chat 00 / backend |

## 13. Architecture decisions

| ID | Decision | Rationale |
|---|---|---|
| ADR-05-01 | Chat 05 owns presentation metadata adapters, not canonical executable capability registration | Prevent parallel registries and split-brain ownership |
| ADR-05-02 | Catalogue projection is read-only | Discovery must not create side effects |
| ADR-05-03 | Recommendations reorder/highlight but never filter out eligible ecosystem entries | Preserve user agency and ecosystem completeness |
| ADR-05-04 | Unknown visibility/access/availability fails closed | Avoid accidental exposure or false availability |
| ADR-05-05 | Operational status is a read-only projection of persisted domain state | Prevent fabricated progress |
| ADR-05-06 | Existing module APIs and runtime own execution and confirmation | Preserve authorization and confirmation invariants |
| ADR-05-07 | Cross-workstream wire schemas remain adapters until owners publish contracts | Avoid inventing or prematurely freezing shared interfaces |

## 14. Component responsibilities and non-goals

| Component | Responsibility | Explicit non-goals |
|---|---|---|
| Metadata adapter | Validate and normalize approved projection | Canonical registration, execution, authorization |
| Catalogue projection | Compose eligible discoverable cards | User-specific side effects, hidden module enumeration |
| Recommendation adapter | Apply Chat 03 ranking IDs | Intent inference, eligibility decisions, execution |
| Explorer | Display all eligible public/authenticated cards | Hiding non-recommended items |
| Preview adapter | Render safe read-only summary/details | Mutations, tool execution |
| Status adapter | Display persisted states | Simulated status, local progress invention |
| Search/filter | Query metadata fields | Search private content or bypass visibility |
| Card UI | Communicate capability and access state | Enforce access or confirmation |

## 15. Observability and operational requirements

- Record catalogue request latency, result count, rejected-record count and upstream error class.
- Do not log raw visitor prompts or private capability payloads by default.
- Correlate status badges using opaque source IDs; do not expose internal execution payloads.
- Instrument recommendation adapter availability separately from catalogue availability.
- Provide deterministic empty, partial, stale and error states.
- Avoid high-cardinality metric labels derived from user text or arbitrary capability metadata.

## 16. Phase 1 completion checklist

- [x] Architectural objective and scope boundaries.
- [x] Component decomposition and workstream ownership.
- [x] Logical data flow and request sequence.
- [x] Presentation projection model separated from canonical registry.
- [x] Catalogue request/response and error semantics documented as logical contract.
- [x] Card, availability and recommendation state models.
- [x] Security/privacy threat model and fail-closed controls.
- [x] Architecture decision record.
- [x] Failure behavior, observability and accessibility invariants.
- [x] Explicit list of external contracts that remain integration dependencies.
