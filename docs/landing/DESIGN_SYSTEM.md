# Companion OS Living Intelligence Landing — Design System

**Phase:** 1 — Design System  
**Status:** Implemented baseline; ready for visual integration in Phase 2  
**Implementation branch:** `feat/landing-phase1-design-system`  
**Compatibility baseline:** Existing Sakura Glass application theme and shared frontend stylesheet

## 1. Design direction

The Living Intelligence Landing adopts the existing Companion OS visual identity rather than introducing a competing brand system. The foundation is Sakura Glass: quiet intelligence, atmospheric depth, restrained translucency, technical clarity and accessible interaction.

The visual hierarchy must prioritize the user's task and the companion's actual state. Atmospheric effects are supporting context, not a substitute for readable content or real system feedback.

## 2. Implementation boundaries

The design foundation is implemented as additive semantic CSS custom properties and opt-in utility primitives in `frontend/src/styles.css`.

- Existing Sakura Night and Sakura Day theme variables remain authoritative.
- New `--cos-*` tokens alias existing `--sg-*` values where appropriate.
- New `.cos-*` primitives are opt-in and do not restyle existing workspace selectors.
- No existing component, route, authentication behavior, API contract, 3D renderer or backend behavior is changed.
- The landing can adopt these primitives incrementally without requiring a global workspace redesign.

## 3. Color tokens

| Semantic token | Purpose |
|---|---|
| `--cos-color-canvas` | Application/landing background |
| `--cos-color-surface` | Translucent card and panel surface |
| `--cos-color-surface-solid` | Opaque surface for overlays and controls |
| `--cos-color-surface-raised` | Elevated surface hierarchy |
| `--cos-color-text` | Primary readable text |
| `--cos-color-text-muted` | Secondary labels and supporting text |
| `--cos-color-text-subtle` | Low-emphasis metadata; never use for essential instructions |
| `--cos-color-accent` | Primary Sakura accent |
| `--cos-color-accent-secondary` | Secondary Lavender accent and focus ring |
| `--cos-color-border` | Subtle component boundary |
| `--cos-color-border-strong` | Emphasized boundary |
| `--cos-color-success` / `--cos-color-success-soft` | Verified success state |
| `--cos-color-warning` / `--cos-color-warning-soft` | Pending or caution state |
| `--cos-color-danger` / `--cos-color-danger-soft` | Error or destructive state |
| `--cos-color-info` / `--cos-color-info-soft` | Informational state |

Sakura Night and Sakura Day resolve semantic aliases from the existing `data-theme` selector. Status foreground colors are adjusted for the light theme. Never communicate status through color alone; pair status color with text or an accessible label.

## 4. Typography

- Body: DM Sans with system fallbacks.
- Display/headings: Manrope with DM Sans and system fallbacks.
- Responsive type tokens: `--cos-text-xs`, `--cos-text-sm`, `--cos-text-md`, `--cos-text-lg`, `--cos-text-xl`, `--cos-text-2xl`, `--cos-text-display`.
- Line-height tokens: `--cos-leading-tight`, `--cos-leading-normal`, `--cos-leading-relaxed`.
- Tracking tokens: `--cos-tracking-tight`, `--cos-tracking-label`.

Use display type for the landing's primary statement only. Keep long-form descriptions at a readable measure (`--cos-reading-max`) and avoid using tiny uppercase text for important actions.

## 5. Spacing and layout

The spacing scale uses 4px increments: `--cos-space-1` through `--cos-space-16` (4, 8, 12, 16, 20, 24, 32, 40, 48 and 64px).

Layout tokens:
- `--cos-content-max`: maximum primary content width.
- `--cos-reading-max`: readable text measure.
- `--cos-sidebar-width`: existing desktop workspace navigation reference.
- `--cos-topbar-height`: existing topbar reference.

Use CSS Grid/Flexbox with minmax(0, 1fr) for shrink-safe content. Avoid fixed widths for primary content. Landing-specific responsive composition is implemented in its owning phase, not by changing the existing workspace layout here.

## 6. Shape, elevation and glass

- Radius scale: `--cos-radius-sm`, `--cos-radius-md`, `--cos-radius-lg`, `--cos-radius-xl`, `--cos-radius-2xl`, `--cos-radius-pill`.
- Elevation: `--cos-shadow-sm`, `--cos-shadow-md`, `--cos-shadow-lg`.
- Blur: `--cos-glass-blur`.

Use translucency selectively. Text and interactive controls must retain sufficient contrast over every background. Provide a solid-surface fallback where backdrop filtering is unsupported or expensive.

## 7. Motion

Motion durations: `--cos-motion-fast` (120ms), `--cos-motion-normal` (200ms), `--cos-motion-slow` (320ms). Easing tokens: `--cos-ease-standard` and `--cos-ease-emphasized`.

Motion should clarify transitions and state changes, not simulate work or fabricate progress. Respect `prefers-reduced-motion: reduce`; the `.cos-motion` opt-in scope reduces animation and transition duration for motion-enhanced landing elements.

## 8. Layering

Use the documented stacking tokens rather than arbitrary z-index values:
- `--cos-z-base`
- `--cos-z-sticky`
- `--cos-z-dropdown`
- `--cos-z-overlay`
- `--cos-z-toast`
- `--cos-z-modal`

Interactive overlays must preserve focus management and escape/close behavior in their component implementation.

## 9. Opt-in primitives delivered

| Primitive | Intended use |
|---|---|
| `.cos-surface` | Standard themed translucent surface |
| `.cos-surface--raised` | Higher-emphasis surface |
| `.cos-eyebrow` | Small uppercase section label |
| `.cos-stack` | Vertical layout with tokenized gap |
| `.cos-cluster` | Wrapping horizontal layout with tokenized gap |
| `.cos-divider` | Semantic visual separator |
| `.cos-status` + modifiers | Success, warning, danger and info labels |
| `.cos-focus-ring` | Consistent keyboard focus treatment |
| `.cos-visually-hidden` | Screen-reader-only text |
| `.cos-motion` | Reduced-motion-aware opt-in motion scope |

These primitives establish conventions for later landing components. They do not claim the full landing component library has already been built.

## 10. Accessibility requirements

- All interactive controls require visible keyboard focus.
- Color is never the sole carrier of state or meaning.
- Text/background combinations must be checked for WCAG 2.2 AA contrast during component acceptance.
- Use semantic HTML and correct heading order.
- Dynamic status updates use suitable live-region semantics at the component layer.
- Provide non-voice parity for all core actions.
- Respect reduced motion and avoid essential information conveyed only through animation.
- Keep touch targets comfortably operable on mobile.
- Never remove browser focus outlines without providing an equivalent visible indicator.

## 11. Component usage conventions

1. Use semantic `--cos-*` tokens rather than introducing new hard-coded palette values.
2. Prefer existing shared components where their behavior and semantics fit.
3. Keep landing selectors namespaced with `.cos-` or a landing component prefix.
4. Keep stateful behavior out of CSS primitives.
5. Do not represent agent execution, availability, trust or task completion with decorative animation.
6. Add new tokens only when a semantic gap exists; document their purpose and theme behavior.
7. Test both Sakura Night and Sakura Day, keyboard navigation, narrow viewport and reduced-motion settings.

## 12. Validation status and remaining acceptance

Implemented:
- Semantic color, typography, spacing, radius, elevation, motion, layout and z-index token groups.
- Sakura Night/Day semantic mapping.
- Opt-in surfaces, layout, status, focus and visually-hidden primitives.
- Reduced-motion handling scoped to opt-in motion elements.
- Design-system documentation and explicit reuse boundaries.

Validation evidence:
- GitHub Actions run 49464222433 completed successfully on implementation commit 7267ed77050ec033cb3b86d7974918aa48a30b17.
- The exact-head frontend job passed the user-experience contract checks, Playwright browser acceptance/accessibility checks, and production frontend build.
- The exact-head backend job passed backend tests, SQLite migrations, PostgreSQL migration integration, Docker sandbox isolation and scanned-PDF OCR checks. These are repository-wide CI gates, not visual design certification.

Remaining acceptance:
- Cloudflare preview build for this commit failed and no preview URL was produced; therefore a rendered visual review in Sakura Night/Day and mobile/tablet/desktop cannot be truthfully recorded.
- Contrast must be measured against actual landing component compositions when those components are implemented in later phases.
- Independent design-system review has not yet been submitted or recorded.

**Phase 1 implementation is complete. Phase acceptance remains pending preview/visual evidence and an independent design review.**