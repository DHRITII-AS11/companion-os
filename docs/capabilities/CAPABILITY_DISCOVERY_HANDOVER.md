# Chat 05 — Capability Discovery Handover

**Phase:** 16 — Handover  
**Implementation status:** Phases 0–16 implementation artifacts are present on this workstream branch.  
**Review status:** Formal cross-workstream approval, visual acceptance and merge are intentionally deferred.

## 1. Workstream responsibility

Chat 05 owns the capability-discovery presentation layer:
- Safe metadata normalization into presentation models.
- Featured/category/all information architecture.
- Capability cards and details panel.
- Local search, intent ranking and explicit preference ranking.
- Read-only persisted-status projection.
- Presentation-level audience fail-closed adapter.
- Accessibility, responsive behavior, performance and regression coverage.

Chat 05 does not own the canonical executable registry, runtime execution, identity/session policy, guest authorization, intent classification, voice, companion rendering, global design tokens or final landing-shell composition.

## 2. Phase completion register

| Phase | Deliverable | Implementation |
|---|---|---|
| 0 | Ecosystem audit | Complete |
| 1 | Discovery architecture | Complete |
| 2 | Registry consumer adapter | Complete |
| 3 | Information architecture | Complete |
| 4 | Capability card system | Implemented; component stylesheet is imported by the card; browser-rendered tests restored |
| 5 | Explorer interactions | Complete |
| 6 | Intent discovery consumer seam | Complete; no upstream transport invented |
| 7 | Details and preview fallback | Complete; metadata-only unless a verified preview contract exists |
| 8 | Persisted status projection | Complete; read-only consumer seam |
| 9 | Guest presentation boundary | Complete; Chat 06 remains authoritative |
| 10 | Explicit personalisation | Complete; in-memory opt-in ranking only |
| 11 | Search | Complete; bounded local search over loaded actor-filtered cards |
| 12 | Accessibility/responsive hardening | Complete at component level |
| 13 | Performance | Complete; memoized derived state and reusable search index |
| 14 | Automated testing | Complete; pure adapter and browser-rendered coverage added |
| 15 | Automated acceptance | Complete; composed acceptance regression suite added |
| 16 | Handover | Complete |

## 3. Key implementation files

### Frontend capability presentation
- frontend/src/capabilities/types.ts
- frontend/src/capabilities/catalogueAdapter.ts
- frontend/src/capabilities/capabilityAudience.ts
- frontend/src/capabilities/informationArchitecture.ts
- frontend/src/capabilities/explorerInteractions.ts
- frontend/src/capabilities/CapabilityCard.tsx
- frontend/src/capabilities/CapabilityExplorer.tsx
- frontend/src/capabilities/CapabilityDetailsPanel.tsx
- frontend/src/capabilities/capabilityDetails.ts
- frontend/src/capabilities/capabilityStatus.ts
- frontend/src/capabilities/capabilityPersonalization.ts
- frontend/src/capabilities/capabilitySearch.ts
- frontend/src/capabilities/intentDiscovery.ts

### Styles and tests
- frontend/src/capabilities/capabilityCards.css
- frontend/src/capabilities/capabilityExplorer.css
- frontend/src/capabilities/capabilityDetails.css
- frontend/src/capabilities/CapabilityCardTestHarness.tsx (test-only harness; not imported by production entry points)
- frontend/tests/e2e/capability-registry.spec.ts
- frontend/tests/e2e/capability-render.spec.ts
- frontend/tests/e2e/capability-acceptance.spec.ts

### Phase documentation
- docs/capabilities/CAPABILITY_DISCOVERY_ARCHITECTURE.md
- docs/capabilities/CAPABILITY_DETAILS_AND_PREVIEWS.md
- docs/capabilities/CAPABILITY_STATUS_PROJECTION.md
- docs/capabilities/CAPABILITY_GUEST_ACCESS.md
- docs/capabilities/CAPABILITY_PERSONALIZATION.md
- docs/capabilities/CAPABILITY_SEARCH.md
- docs/capabilities/CAPABILITY_ACCESSIBILITY_RESPONSIVE.md
- docs/capabilities/CAPABILITY_PERFORMANCE.md
- docs/capabilities/CAPABILITY_TEST_STRATEGY.md
- docs/capabilities/CAPABILITY_ACCEPTANCE.md
- docs/capabilities/CAPABILITY_CARD_DESIGN_SYSTEM.md

## 4. Safety and truthfulness invariants

- The shared Landing v1.0.0 adapter remains the only source for the registry projection.
- No second executable capability registry or runtime was introduced.
- Actor audience must come from trusted session/policy composition; unknown audience fails closed.
- Guest presentation accepts only guest_allowed=true and risk_tier=A0.
- Frontend filtering and recommendation ranking are not authorization.
- Intent and personalisation reorder only; they never remove catalogue entries or change permissions.
- Personalisation requires an explicit enabled preference snapshot; Chat 05 does not persist it.
- Status appears only when a valid persisted projection is supplied.
- Details show metadata-only fallback when preview content is not verified.
- Destinations are rendered only when they are safe same-origin application paths.
- No mutating module endpoint is called from discovery presentation.
- Unknown metadata is not promoted into positive maturity, risk, availability or progress claims.

## 5. Validation commands

Run from frontend:
- npm ci
- npm run build
- npx playwright test tests/e2e/capability-registry.spec.ts
- npx playwright test tests/e2e/capability-render.spec.ts
- npx playwright test tests/e2e/capability-acceptance.spec.ts
- npx playwright test

The browser tests require the repository Playwright webServer configuration and its backend test environment.

## 6. Cross-workstream integration dependencies

These are not blockers to the Chat 05 consumer-side implementation, but remain required before full product acceptance:

1. Chat 00: publish and wire the canonical landing catalogue transport, cursor semantics and any supported preview metadata.
2. Chat 03: publish stable landing intent/recommendation and persisted status transport contracts. Chat 05 currently consumes bounded local adapter shapes only.
3. Chat 06: enforce identity, guest eligibility and authorization server-side. Chat 05's audience boundary is presentation-only.
4. Chat 02: integrate the shared design tokens and review the card/details surfaces in Sakura Night and Sakura Day.
5. Chat 07: compose the explorer into the landing shell, wire trusted actor context and upstream data providers, and run cross-workstream integration QA.
6. Owning module teams: provide safe read-only preview references/APIs and route destinations where supported.

## 7. Known limitations

- Local search covers only the loaded catalogue page; no server-wide search or cursor contract is claimed.
- Intent and status are not live-wired because the reviewed upstream API contract does not publish the necessary stable transport.
- Personalisation is intentionally in-memory and opt-in; no profile persistence contract is assumed.
- Real preview content is not rendered without an owning-module read-only contract.
- Component-level responsive/accessibility tests do not substitute for final landing-shell visual review.
- The test harness verifies components independently and is not part of the production application entry point.

## 8. Pull request handling

- Repository: DHRITII-AS11/companion-os
- Branch: feat/chat05-capability-discovery
- Pull request: #54
- Base: main
- PR remains open and draft.
- No approval, review-state transition, merge, deployment or release action is performed by this handover.

## 9. Final implementation handoff

All Chat 05-owned phase implementation artifacts through Phase 16 are committed to this branch. The final exact-head GitHub Actions result must be recorded separately; a previous green Phase 6 checkpoint does not validate later commits. Cross-workstream issues and remaining integration gaps are to be discussed during the final review stage.
