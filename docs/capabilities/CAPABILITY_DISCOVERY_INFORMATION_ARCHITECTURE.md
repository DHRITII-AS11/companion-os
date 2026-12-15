# Chat 05 — Capability Discovery Information Architecture

**Phase:** 3 — Information architecture  
**Status:** Implemented as a presentation taxonomy and deterministic catalogue-section builder.  
**Depends on:** Phase 2 capability card projection; Landing v1.0.0 category enum.

## 1. Purpose

Define how an already-approved capability catalogue is organized for discovery. This phase owns browse taxonomy, section composition and stable presentation ordering. It does not create capability metadata, authorize actors, decide public eligibility, infer intent, or execute modules.

## 2. Discovery hierarchy

The explorer uses three complementary layers:

1. **Featured** — a small, explicitly curated ordered set. The section is empty unless product configuration supplies IDs that exist in the current eligible catalogue. Featured placement is editorial emphasis, not a maturity or access assertion.
2. **Browse by category** — populated category sections in a stable taxonomy order. Cards inside each category are alphabetically ordered by title, with ID as a deterministic tie-breaker.
3. **All capabilities** — the complete input catalogue, independently sorted for predictable browsing. A card's absence from Featured never removes it from All.

A capability may appear in Featured and its category section while remaining a single item in the All catalogue. Section membership is a view, not a duplicate registry.

## 3. Controlled category taxonomy

Category IDs match the Landing v1.0.0 schema exactly:

| ID | Display label | Browse intent |
|---|---|---|
| `research` | Research | Find, organize and reason over information |
| `workspace` | Workspaces | Build and manage focused work environments |
| `learning` | Learning | Learn, practise and develop skills |
| `productivity` | Productivity | Plan work and manage day-to-day execution |
| `creative` | Creative | Create and refine original work |
| `system` | Companion OS | Explore platform-level capabilities and settings |
| Unknown legacy value | Other capabilities | Preserve discoverable metadata without inventing a taxonomy mapping |

The "Other capabilities" bucket is a defensive presentation fallback for older/local card models. The Landing v1.0.0 adapter rejects categories outside its canonical enum, so this fallback does not broaden the shared API contract.

## 4. Implementation

- `frontend/src/capabilities/informationArchitecture.ts` exports the taxonomy and `buildCapabilityExplorerIA`.
- The builder accepts a list already filtered by the authoritative catalogue/policy adapter.
- Optional `featuredIds` are intersected with the supplied catalogue; unknown and duplicate IDs are ignored.
- Category groups are generated only when populated; no empty category sections or fake cards are emitted.
- The All list contains every input item exactly once and is sorted without mutating the caller's array.
- The builder has no network, storage, session, intent, or execution dependencies.

## 5. Data and ownership boundaries

| Concern | Owner / rule |
|---|---|
| Canonical capability identity and metadata | Chat 00 shared registry |
| Actor visibility and guest eligibility | Backend policy / Chat 06 |
| Category values | Landing v1.0.0 schema |
| Featured editorial IDs and copy | Product configuration; only IDs present in eligible catalogue render |
| Intent-driven ranking | Chat 03; later phase consumes approved ranking signals |
| Card primitives, tokens and responsive presentation | Chat 02 |
| Route availability and execution | Owning module and canonical backend runtime |

Chat 05 does not infer product readiness from code presence, create a public catalogue, or claim that a module is guest-accessible. Unknown and unverified maturity remain unchanged.

## 6. Interaction model

- Opening the explorer presents Featured when configured, category browse sections, and the complete All catalogue.
- Selecting a category is a browse/navigation action only.
- Search and filters in later phases operate over the same eligible catalogue projection.
- Recommendations in Phase 6 may change featured emphasis or ordering but cannot remove an item from All or change category/access eligibility.
- Selecting a card opens only an approved preview or existing destination supplied by later integration; this phase creates no routes.

## 7. Failure and edge cases

| Condition | Behavior |
|---|---|
| No eligible cards | Empty catalogue; no synthetic category or featured card |
| No featured IDs/configuration | Empty Featured section |
| Unknown featured ID | Ignore it |
| Duplicate featured ID | Render once |
| Unknown category in legacy presentation data | Group under Other capabilities |
| Recommendation adapter absent | Existing neutral catalogue order; All remains complete |
| Catalogue/policy source unavailable | Upstream safe error/empty state; IA builder is not a fallback data source |

## 8. Phase 3 validation

Automated tests cover:
- Canonical category grouping and deterministic category order.
- Unknown-category fallback for legacy presentation values.
- Featured ID intersection, deduplication and unknown-ID rejection.
- Completeness of the All catalogue.
- Stable title sorting and non-mutation of the source array.

## 9. Phase exit criteria

- [x] Featured, category browse and complete explorer hierarchy defined.
- [x] Controlled category labels and ordering match Landing v1.0.0.
- [x] Deterministic pure section builder implemented.
- [x] Featured configuration cannot inject unknown cards or hide eligible cards from All.
- [x] Ownership boundaries and future Chat 02/03/06 integration seams documented.
- [x] Automated tests added; exact-head CI verification is tracked separately.
