# WS-01 Phase 12 — Testing & QA

## Scope

Phase 12 hardens automated quality gates for the existing single Three.js Companion renderer. It adds deterministic edge-case coverage for the Phase 11 performance controls without changing renderer ownership, task-state production, speech generation, capability-card behavior or landing-page composition.

## Automated coverage

- Drawing-buffer pixel-ratio cases below, at and above the configured 1.5 cap.
- Invalid, non-finite and absent device-pixel-ratio values; invalid caps fall back to the safe default.
- Visibility gating across visible, hidden, in-viewport and offscreen combinations.
- Strict boolean handling for visibility inputs, including malformed values.
- Repeated visible → hidden/offscreen → visible transitions to guard the render-activity decision contract.
- The tests run through the existing `npm run test:unit` command and are automatically included by its `tests/unit/*.test.mjs` glob.

## Regression gates

The existing CI workflow continues to run:
- Blender profile validation, rig/weight/expression/animation tests, GLB generation and GLB structural validation.
- Backend tests and database migration integration.
- Frontend unit tests, UX contract validation, browser acceptance and accessibility tests.
- Generated GLB viewer acceptance across Chromium/SwiftShader, Firefox, WebKit, Android Chromium emulation and iOS WebKit emulation.
- TypeScript production build.

## QA boundaries

- Automated browser emulation is not a substitute for physical-device GPU, thermal, battery, microphone or speaker testing.
- Browser visibility tests validate the deterministic render-activity policy; actual scheduling remains browser-controlled.
- Performance budgets are guardrails, not a claim of a specific FPS on all hardware.
- No visual identity approval, product sign-off or PR merge is part of this phase.
