# Companion OS Living Intelligence Landing — Phase 2 Architecture

**Phase:** 2 — Landing Architecture  
**Status:** In progress — architecture baseline recorded; implementation and validation remain  
**Branch:** `feat/landing-phase2-architecture`  
**Parent:** `feat/landing-phase1-design-system`  
**Base relationship:** Stacked on Phase 1; do not retarget to `main` until Phase 1 is reviewed and integrated.

## 1. Phase objective

Establish a maintainable landing-page application boundary and navigation model around the existing Companion OS workspace. The public experience must be a distinct presentation surface, not a replacement for the authenticated workspace and not a second implementation of existing product capabilities.

Phase 2 owns the landing composition, route boundary, shared landing layout primitives, and integration seams. It does not implement the 3D companion, AI orchestration, voice engine, guest authorization, or self-service authentication.

## 2. Repository facts verified before design

- The frontend is React 19 + TypeScript + Vite.
- `frontend/src/main.tsx` currently mounts `<AuthGate><App /></AuthGate>`; the authentication gate currently encloses the entire application.
- `frontend/src/App.tsx` is the existing workspace shell and owns hash-based section navigation, workspace navigation, and product views.
- The existing route model uses hashes such as `#/overview`; `App` maps unknown hashes back to Overview.
- `frontend/src/api` is the existing API integration boundary and must remain the source of backend requests.
- The existing `Companion3D` component and workspace product components must be reused through their owning integration workstreams, not cloned.
- `frontend/src/styles.css` is the shared stylesheet. Phase 1 adds opt-in `--cos-*` tokens and `.cos-*` primitives without restyling existing workspace selectors.
- No dedicated router dependency is present in `frontend/package.json`; adding one is not justified for this phase without a demonstrated need.

## 3. Architectural decisions

### 3.1 Preserve the workspace

- Keep the current workspace `App` and its hash-based navigation behavior intact.
- Do not rename or rewrite existing workspace views as part of the landing shell.
- The authenticated workspace remains reachable at a dedicated application entry path once the route boundary is implemented.
- Existing deep links and current workspace hashes must continue to resolve as before.

### 3.2 Separate public presentation from authenticated product

- Introduce a lightweight top-level route resolver at the application entry boundary.
- Public landing route and workspace route must be selected before mounting the workspace authentication gate.
- The public landing shell must not depend on authenticated workspace state merely to render.
- The workspace route must continue to mount the existing `AuthGate` and `App` together.
- A guest trial must not be inferred from a client-side flag. Any trial capability or quota requires server-issued identity/session and server-side enforcement from the backend/auth workstream.
- Until those contracts exist, public landing CTAs may navigate to documented product/auth entry points but must not claim that guest execution is available.

### 3.3 Routing compatibility

- Preserve the existing `#/...` workspace section navigation for compatibility.
- Use pathname-level separation for the public landing and workspace entry so public routing does not collide with legacy workspace hashes.
- Support direct navigation and browser back/forward behavior.
- Unknown public paths must render a deliberate not-found or safe landing fallback; unknown workspace hashes must retain the existing Overview fallback.
- Avoid adding a routing library unless route complexity or test evidence establishes the need.

### 3.4 Component boundaries

Proposed ownership boundary:

- `src/landing/LandingExperience.tsx`: public landing page composition and section ordering.
- `src/landing/LandingHeader.tsx`: public navigation and primary CTA presentation.
- `src/landing/LandingFooter.tsx`: public footer and secondary navigation.
- `src/landing/landing.types.ts`: presentation-only local types where needed; do not duplicate backend API contracts.
- `src/AppRouter.tsx` (or equivalent small entry resolver): chooses public landing vs authenticated workspace.
- `src/main.tsx`: mounts the route resolver, not a global AuthGate wrapper.

These are proposed boundaries, not permission to duplicate product capability implementations. Keep components small and data-driven; do not create a generic framework for a single landing page.

### 3.5 Styling and accessibility

- Use Phase 1 `--cos-*` tokens and `.cos-*` primitives.
- Namespace new page selectors with `.cos-landing` or component-scoped `.cos-landing__*` names.
- Do not modify existing workspace layout selectors.
- Use semantic landmarks, one page-level `h1`, visible focus, keyboard-operable navigation, descriptive link names, and skip navigation.
- Respect reduced motion; no animation may imply agent progress, availability, or successful execution.
- The landing must remain usable without WebGL, voice input, or JavaScript-enhanced motion.

## 4. Integration contracts and ownership

| Concern | Landing responsibility | External owner / constraint |
|---|---|---|
| 3D companion | Reserve a stable presentation slot and loading/fallback boundary | Chat 01 owns model, rig, animation, export and renderer integration |
| AI/agent activity | Render only verified state delivered by the agent interface | Chat 03 owns reasoning, orchestration and execution |
| Voice | Provide accessible controls and non-voice parity when contract is available | Chat 04 owns speech input/output engine |
| Capability catalogue | Render registry-backed capability metadata | Chat 05 owns capability registry |
| Guest identity and quotas | Never enforce security in frontend; display server-derived state only | Chat 06 / backend auth owner |
| Sign-in and registration | Present supported entry points only | Auth backend owner; current principal provisioning is not public self-service signup |

No fabricated status, progress, capability, account state, guest quota, or model-training claim is permitted.

## 5. Phase 2 implementation sequence

1. Add the route resolver while preserving existing workspace mounting and deep links.
2. Add the public landing component boundary and semantic page skeleton.
3. Add shared header/footer and section anchors using Phase 1 tokens.
4. Add route-level error and unknown-path behavior without changing workspace error handling.
5. Add route tests for public landing, workspace entry, legacy hash navigation, unknown routes, and browser history.
6. Run exact-head frontend typecheck/build, UX contract checks, Playwright browser/accessibility tests, and repository CI.
7. Open a stacked PR targeting `feat/landing-phase1-design-system`; do not merge or retarget independently.

## 6. Explicit non-goals

- No redesign or replacement of the existing workspace.
- No implementation of the approved holographic 3D character.
- No AI chat backend, agent orchestration, speech engine, guest session, quota enforcement, or self-service registration.
- No payment, billing, database, or backend API changes.
- No production deployment or external service configuration.
- No modification of files owned by other workstreams unless coordinated and strictly necessary for the application entry boundary.

## 7. Acceptance criteria

Phase 2 is complete only when:

- Public landing and authenticated workspace have separate, deterministic entry boundaries.
- Existing workspace behavior and deep links remain functional.
- Public landing can render without authenticated workspace state.
- Navigation is keyboard accessible and has correct semantics.
- No duplicate product capability or backend contract is introduced.
- Route and browser-history tests pass.
- Exact-head frontend build, Playwright acceptance/accessibility checks, and required CI pass.
- The implementation PR clearly identifies its Phase 1 parent and remains unmerged pending the agreed integration/review process.

## 8. Dependency and release note

Phase 1 implementation and exact-head automated CI are complete. Phase 1's independent design review and rendered preview review remain outstanding because its Cloudflare preview deployment failed and no preview URL was produced. Phase 2 is being developed as a stacked, isolated branch against the Phase 1 branch; this does **not** mark Phase 1 independently accepted, merge Phase 1, or authorize Phase 2 integration into `main`.
