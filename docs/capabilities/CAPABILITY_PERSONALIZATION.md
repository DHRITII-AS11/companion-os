# Chat 05 — Explicit Capability Personalisation

**Phase:** 10 — Personalisation  
**Status:** Consumer-side, opt-in ranking implemented; persistent preference storage and upstream consent state remain external.

## Behavior

- The explorer accepts an optional preference snapshot from its composition owner.
- Preferences are applied only when enabled is exactly true and the object has the exact bounded shape.
- Explicit favorite capability IDs rank first; explicitly preferred canonical categories rank next.
- Relative source order is stable within equal ranks.
- Every capability remains in the result. Preferences cannot filter, hide, authorize or execute capabilities.
- Invalid, absent, oversized or disabled preference snapshots preserve neutral order.
- The explorer does not read localStorage, cookies, profile data or raw visitor text and does not persist preferences.
- Intent ranking is applied after preference ranking; both remain presentation-only.

## Consent and ownership

The composition owner must obtain an explicit, consented preference snapshot and pass it to Chat 05. Chat 05 does not infer consent or create a storage contract. Chat 06/backend policy remains authoritative for access.

## Tests

Covers opt-in ranking, favorite/category priority, stable ordering, complete catalogue retention and fail-neutral behavior for invalid or disabled preferences.
