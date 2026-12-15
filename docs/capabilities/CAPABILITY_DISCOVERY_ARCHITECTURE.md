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
