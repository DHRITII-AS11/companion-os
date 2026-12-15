# Companion OS Landing — Phase 3 Hero and Companion Integration

**Phase:** 3 — Landing Hero / 3D Companion Presentation  
**Status:** Visual refinements committed; final acceptance pending exact-head CI and human visual review  
**Branch:** `feat/landing-phase3-hero-companion`  
**Parent:** `feat/landing-phase2-architecture` at `42b2e1f80dcdaca8f4a3fb68aee272d06ab06f8d`  
**Workstream:** Chat 02 — Landing Experience

## 1. Objective

Deliver a responsive public landing hero with a prominent presentation of the existing Companion renderer, clear product positioning, and capability discovery without duplicating other workstreams or implying unimplemented functionality.

## 2. Existing renderer integration

- Landing imports the existing `frontend/src/components/Companion3D.tsx` through `LandingCompanionStage.tsx`.
- The existing Three.js scene, procedural fallback, GLTFLoader, AnimationMixer, morph-target and speech-event implementation remain owned by WS-01.
- No second Three.js renderer, GLB loader, animation system, character persistence path or backend endpoint is introduced.
- Landing adapter lazily mounts the renderer, respects reduced motion, and adapts WebGL failure copy for public-page context.
- The current visible preview still reflects the renderer/asset currently available on the branch. The final WS-01 holographic character asset is not claimed as delivered or approved.

## 3. Visual-review fixes in this revision

- Strengthened the desktop hero hierarchy and enlarged the Companion visual stage.
- Reduced excessive vertical whitespace between the hero, platform, capability and closing sections.
- Replaced the single capability placeholder panel with four responsive discovery cards: Learn, Build, Create and Explore.
- Each card routes to the existing authenticated workspace overview. Descriptions are ecosystem categories, not claims that a particular feature is enabled for every account.
- Added a clear access qualification: available tools and workflows depend on workspace access.
- Preserved the approved dark / Sakura-accent visual direction and landing-only CSS namespace.
- Added responsive one-column/two-column capability layouts and reduced-motion-safe hover behavior.

## 4. Ownership and safety

- No changes to `Companion3D.tsx`, Blender sources/assets, Character Studio backend, voice, intelligence, capability registry, authentication, guest permissions, APIs or database.
- No agent activity, progress, success, availability or execution state is simulated.
- No public chat, speech recognition, TTS, guest session or private profile data is added.
- No merge to `main`; PR remains stacked on Phase 2.

## 5. Automated coverage

- Public landing renders without mounting the authenticated workspace.
- Semantic section navigation and legacy workspace routes remain covered.
- Existing Companion renderer mounts when the preview approaches the viewport.
- Reduced-motion mode renders an accessible static presentation without WebGL.
- Simulated WebGL failure verifies truthful fallback copy and accessible labeling.
- Capability discovery renders four cards and routes them to the existing workspace entry.

## 6. Phase 3 exit criteria

- [x] Responsive landing hero uses the existing Companion3D renderer through an isolated adapter.
- [x] Renderer internals remain untouched and under WS-01 ownership.
- [x] Desktop/mobile visual hierarchy and vertical rhythm refined from human screenshot feedback.
- [x] Capability discovery cards added without fabricating availability or backend behavior.
- [x] Reduced-motion and WebGL fallback paths retained.
- [x] Playwright coverage extended for capability discovery.
- [ ] Exact-head CI for the latest visual-refinement commit passes.
- [ ] Human re-review of the updated desktop and mobile preview is completed.
- [ ] WS-01 final character asset/manifest is generated, independently accepted and integrated through its owned contract.

**Decision:** Landing-owned visual fixes are implemented. Do not mark Phase 3 fully accepted until the latest exact-head CI and human re-review pass. Final character-art acceptance remains a WS-01 dependency and cannot be substituted by landing CSS.
