# Chat 05 — Capability Card Design System

**Phase:** 4 — Card design system  
**Status:** Component and stylesheet implemented; browser-rendered component coverage added in Phase 14. Final shell visual review remains deferred to cross-workstream integration.  
**Workstream:** WS-05 / Chat 05  
**Design dependency:** WS-02 / Chat 02 design-system foundation (PR #38, implementation commit `26a40226e9f77d83af520871d406b8fc769069b0`).

## 1. Objective

Provide reusable capability-card presentation components that consume the shared Companion OS Sakura Glass semantic design tokens. Chat 05 owns the capability-card composition and its presentation of capability metadata. Chat 02 owns the global design tokens, visual language and landing primitives.

This phase does not create a second token system, alter the shared stylesheet, build the landing page, or connect execution/authorization behavior.

## 2. Shared design-system contract

The implementation follows Chat 02's `docs/landing/DESIGN_SYSTEM.md` and PR #38:

- Semantic `--cos-*` tokens remain the styling source of truth.
- Existing Sakura Night/Day theme variables remain authoritative.
- Card selectors are namespaced `.cos-capability-*`.
- Existing workspace components are not restyled.
- Focus, status and motion must remain accessible.
- Token fallbacks are local CSS fallback values only; this stylesheet does not redefine global tokens.

The dependency branch/PR is currently separate from Chat 05's branch. The CSS therefore consumes the documented token names with safe fallbacks. The owning landing composition root should load `capabilityCards.css` when WS-02's design-system stylesheet and the landing shell are integrated. Chat 05 does not modify `frontend/src/styles.css` or `frontend/src/main.tsx`.

## 3. Components delivered

File: `frontend/src/capabilities/CapabilityCard.tsx`

- `CapabilityCard`: semantic article with title, summary, category, availability, access requirement, optional tags, known risk tier, confirmation requirement, and verified maturity signals.
- `CapabilityCardGrid`: responsive grid wrapper.
- `CapabilityCardSkeleton`: static loading placeholder with no fabricated progress.

Styles: `frontend/src/capabilities/capabilityCards.css`

- Responsive auto-fit card grid.
- Sakura Glass token-driven surface, border, radius, spacing, typography and elevation.
- Clear category and availability labels.
- Compact metadata and tag presentation.
- Keyboard-visible focus treatment for the action.
- Small viewport layout adjustments.
- Theme-token fallbacks without introducing global token definitions.

## 4. State and truthfulness rules

| Input state | Card behavior |
|---|---|
| `available` | Displays “Available” |
| `limited` | Displays “Limited availability” |
| `unavailable` | Displays “Unavailable”; action is suppressed |
| Unknown risk tier | Risk label is omitted |
| Unknown/false maturity | Not promoted to a positive maturity claim; only explicit `true` values are shown |
| Null status | No status row is rendered |
| Persisted status present | Shows the supplied state and timestamp only |
| No consumer action callback | No interactive action is rendered |
| Consumer callback supplied | “Explore capability” button calls the callback; it does not itself authorize or execute |
| Confirmation required | Displays an explicit confirmation-required metadata label |

The card is a read-only projection. It does not decide actor access, public visibility, guest eligibility, policy, route validity, preview availability, or execution permission. The callback is a UI event seam only; the receiving application must use the canonical route/runtime and policy contracts.

## 5. Accessibility

- Uses semantic `article`, heading, list, button and `time` elements.
- Action is a real button with a capability-specific accessible name.
- Action is not rendered unless supplied by the consumer and the capability is not unavailable.
- Availability is represented by text as well as styling; color is not the only signal.
- Skeleton is hidden from assistive technology because it contains no user-facing content.
- Responsive layout uses shrink-safe grid sizing and avoids fixed card widths.
- No essential animation is used; reduced-motion behavior is explicitly safe.

## 6. Ownership and integration

| Concern | Owner |
|---|---|
| Global Sakura Glass tokens and shared primitives | Chat 02 |
| Capability card model, metadata mapping and card composition | Chat 05 |
| Intent ranking/recommendation signals | Chat 03 |
| Persisted agent/task status source | Chat 03 / runtime producer |
| Actor and guest access enforcement | Chat 06 / backend policy |
| Capability execution and destination implementation | Canonical runtime / module owner |
| Final landing shell integration and responsive composition | Chat 02 / Chat 07 integration |

No global stylesheet, app root, route, runtime, backend or other workstream file was modified.

## 7. Validation

Playwright coverage added for:
- Semantic card markup and metadata display.
- No invented status or maturity claims.
- No action without a consumer callback.
- Unavailable capability action suppression.
- Rendering only explicitly supplied status and verified maturity.

Exact-head CI is required to validate the TypeScript production build, the new rendering tests and the repository's existing browser acceptance/backend gates. No visual screenshot review is claimed from source-only checks.

## 8. Phase exit checklist

- [x] Shared Chat 02 design-system contract inspected and pinned.
- [x] Reusable capability card, grid and skeleton components implemented.
- [x] Token-consuming, namespaced stylesheet implemented.
- [x] Availability, access, risk, confirmation, maturity and status presentation rules defined.
- [x] No fabricated state, execution, preview, route or authorization behavior.
- [x] Browser-rendered component tests added in Phase 14 using the test-only Vite harness.
- [x] Ownership and composition-root integration seam documented.
- [ ] Exact-head CI success.
- [ ] Rendered visual review in Sakura Night/Day and responsive breakpoints (dependent on shared landing shell integration).

**Phase 4 code implementation is complete. Phase verification remains pending exact-head CI and rendered visual review during integration.**


## Phase 14 rendering-test restoration

The original server-rendered component tests were removed after a Playwright SSR element-serialization incompatibility. Phase 14 restores coverage using a real Chromium page and a test-only Vite harness. The browser suite verifies semantic rendering, action gating, details keyboard behavior, focus restoration and narrow-viewport overflow. This does not replace the pending Sakura Night/Day landing-shell visual review.
