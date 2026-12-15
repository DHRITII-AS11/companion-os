# Chat 05 — Capability Explorer Interactions

**Phase:** 5 — Interactions  
**Status:** Initial implementation committed; automated verification pending.

## Scope

Phase 5 adds the presentation interaction layer over the Phase 2 normalized catalogue, Phase 3 information architecture and Phase 4 card components. It owns view selection, category selection, visible-card derivation and the explicit card-selection callback seam.

It does not own search (Phase 11), intent inference/ranking (Phase 6), preview/detail content (Phase 7), operational status (Phase 8), guest policy (Chat 06 / Phase 9), routing, authorization or capability execution.

## Implemented behavior

- Three views: Featured, Browse categories and All capabilities.
- Category selection is available only in the category view; clearing a category restores all category cards.
- The complete catalogue remains available in All; view changes do not mutate the source catalogue.
- Unknown or unavailable capability IDs cannot become selected through the interaction reducer.
- Unavailable cards continue to suppress their action through the Phase 4 card contract.
- A consumer callback may receive a selected card. The explorer does not navigate, authorize or execute it.
- Empty featured and empty category states are explicit and do not synthesize cards.
- View and category controls expose aria-pressed; visible result count is announced with aria-live.

## Files

- frontend/src/capabilities/explorerInteractions.ts: pure state reducer and visible-card selector.
- frontend/src/capabilities/CapabilityExplorer.tsx: interactive explorer component.
- frontend/src/capabilities/capabilityExplorer.css: namespaced interaction styles with shared token fallbacks.

## Safety and ownership

The component accepts only already-normalized, already-policy-filtered card models. Client-side state is presentation only. The callback is an event seam; the consumer must route through the owning module and its existing backend policy/runtime. No new route, API, registry or authorization behavior is introduced.

## Validation plan

Automated tests cover view transitions, category filtering, full-catalogue retention, unavailable/unknown selection rejection and non-mutation. Exact-head CI and visual integration review remain required.
