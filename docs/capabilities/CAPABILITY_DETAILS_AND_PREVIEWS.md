# Chat 05 — Capability Details and Previews

**Phase:** 7 — Details and previews  
**Status:** Consumer-side details presentation implemented; live preview integration remains dependent on verified owning-module preview contracts.

## Implementation

- Added a details projection and reusable CapabilityDetailsPanel.
- Selecting an available card reveals a non-modal, labelled details section with summary, availability, access requirement, known risk and confirmation metadata.
- Unknown risk is omitted. Unknown destination is not rendered as a link.
- Destination values are restricted to same-origin absolute application paths. Protocol-relative URLs, schemes, backslashes, control characters and oversized values are rejected.
- When preview metadata is absent, the panel explicitly says that only metadata is available.
- When metadata says a preview exists, the panel does not invent preview content or embed a guessed endpoint; it leaves rendering to the owning module.
- Existing read APIs inspected include Academy Knowledge Library, Engineering Arena and Agent Runtime. Their read routes are protected and domain-specific; they are not generic capability preview endpoints. Mutating routes such as quiz generation, plan execution, workspace creation, publishing and submissions are not called by this presentation layer.

## Ownership and constraints

Chat 05 owns the presentation panel and safe destination projection. Module owners retain preview rendering, data access, authorization and execution. The server remains authoritative. No backend endpoint, preview payload or route was invented.

## Tests

- Safe same-origin destination accepted.
- Protocol-relative, external, malformed and control-character destinations rejected.
- Unavailable capability cannot expose a destination.
- Missing preview remains metadata-only.
- Confirmation/access/risk metadata are represented without creating an action.

## Deferred integration

A real preview requires a canonical registry preview reference and an owning-module read-only API contract. Until both exist, metadata-only details are the truthful fallback.
