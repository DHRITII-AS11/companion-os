# Chat 05 — Intent Discovery Integration

**Phase:** 6 — Intent discovery  
**Status:** Consumer adapter and presentation ranking implemented; upstream classifier-to-landing transport remains an integration dependency.

## Contract boundary

Chat 03's intent_classification purpose emits exactly three fields:

- intent: non-empty string, maximum 80 characters.
- confidence: finite number from 0 through 1.
- entities: array of at most 12 strings, each maximum 80 characters.

Chat 05 consumes that result through the optional intentClassification prop on CapabilityExplorer. This is a typed consumer seam for an already-produced Chat 03 result. It does not invoke the model, create a new endpoint, infer intent from raw visitor text, or define a competing classifier/recommendation service.

The Chat 03 branch currently contains the bounded model adapter and strict purpose-output validation, but the reviewed API contract does not publish a landing intent/recommendation endpoint or a stable recommendation response envelope. Therefore the result must be injected by the eventual composition owner once that upstream transport is available. Until then, omitting the prop preserves neutral curated ordering.

## Ranking behavior

- Reject malformed objects, extra/missing fields, invalid confidence values, oversized entity arrays and invalid entity values.
- Require confidence >= 0.60 before applying a signal. This is a Chat 05 presentation threshold, not a Chat 03 classifier policy or authorization decision.
- Compare the normalized intent label to each card's approved intentHints using exact, case-insensitive, whitespace-normalized matching.
- Move matching cards to the front while preserving relative order within matching and non-matching groups.
- Retain every input card. Intent never filters the catalogue, changes visibility/access/availability, grants permission, invokes a capability or changes routing.
- Ignore entities values for ranking; they are validated for contract shape but are not used as discovery keys.
- If the signal is absent, invalid, below threshold or has no matching hints, retain neutral ordering.
- When a match exists in the current view, announce “Suggested for your goal” alongside the existing live result count.

## Ownership and safety

- Chat 03 owns intent classification and its model output.
- Chat 05 owns the presentation adapter, intent-hint matching and ordering only.
- Chat 00 / Chat 07 own composition and cross-workstream wiring.
- Chat 06 remains authoritative for actor/session and guest policy.
- Recommendation output is never an authorization input.
- No raw prompt, entity values or classification payload is logged or persisted by this adapter.

## Files

- frontend/src/capabilities/intentDiscovery.ts
- frontend/src/capabilities/CapabilityExplorer.tsx
- frontend/tests/e2e/capability-registry.spec.ts

## Validation

- [x] Strictly validate Chat 03's existing intent-classification output shape.
- [x] Apply stable exact-match ranking from capability intentHints.
- [x] Preserve all cards and neutral ordering for invalid/low-confidence signals.
- [x] Keep intent influence presentation-only and non-authoritative.
- [x] Add adapter, ranking, malformed-signal and exact-match regression tests.
- [ ] Exact-head push and pull-request CI success for the Phase 6 implementation.
- [ ] Composition-root wiring once Chat 03 publishes a supported transport seam (Chat 00 / Chat 07).
