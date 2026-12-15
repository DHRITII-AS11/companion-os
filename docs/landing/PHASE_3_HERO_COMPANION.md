# Companion OS Landing — Phase 3 Hero and Companion Integration

**Phase:** 3 — Landing Hero / 3D Companion Presentation  
**Status:** Implementation submitted for exact-head validation  
**Branch:** `feat/landing-phase3-hero-companion`  
**Parent:** `feat/landing-phase2-architecture` at `42b2e1f80dcdaca8f4a3fb68aee272d06ab06f8d`  
**Workstream:** Chat 02 — Landing Experience

## 1. Objective

Turn the Phase 2 public landing introduction into a responsive hero composition and integrate the repository's existing Three.js Companion viewer as its visual focal point.

This phase is a presentation/integration task. It does not author a new character, alter the renderer, claim final character-art approval, or connect agent/voice execution.

## 2. Existing implementation reused

- Landing imports the existing `frontend/src/components/Companion3D.tsx` through a landing-only adapter.
- The existing Three.js scene, procedural fallback, GLTFLoader, AnimationMixer, morph-target and speech-event implementation remain owned by WS-01.
- No second Three.js renderer, GLB loader, animation system, character persistence path or backend endpoint is introduced.
- The landing adapter has no new props or events to impose on the renderer.

## 3. Landing-owned implementation

- Replace the centered text-only intro with a responsive two-column hero: product message/actions and companion visual preview.
- Add an isolated visual frame, preview label, ambient ring treatment and caption using Phase 1 design tokens.
- Keep the hero CTA pointed at the existing authenticated workspace entry.
- Lazy-mount the renderer when the preview approaches the viewport, then disconnect the observer.
- Respect `prefers-reduced-motion` by rendering an accessible static presentation and not mounting WebGL.
- Preserve the renderer's WebGL creation failure fallback and adapt its workspace-specific fallback copy to truthful public-landing messaging.
- Keep all new CSS under `.cos-landing__*`; do not restyle workspace `.avatar-stage` usage.

## 4. Explicit acceptance boundary

This integration does **not** claim that the final approved holographic character is ready.

The Phase 0 WS-01 audit records that the existing procedural character is a starter model and that visual approval, real asset inspection, browser/device profiling and licensing checks require separate evidence. WS-01 PR #37 is independently developing its technology proof-of-concept and must retain ownership of Blender scripts, generated GLB/manifest, renderer internals and asset validation.

Until the WS-01 asset is generated, reviewed and integrated through its accepted contract, the landing visual is only the existing renderer's current preview/fallback. The label therefore says “visual preview”, not “live”, “production-ready” or “approved final character”.

## 5. Safety and ownership

- No agent activity, progress, success, availability or execution state is simulated.
- No chat, speech recognition, TTS, guest session, auth, model loading URL or private profile data is added.
- No untrusted asset URL is introduced.
- No changes are made to `Companion3D.tsx`, Blender sources, Character Studio backend, voice, intelligence, capability registry or authentication.
- No merge to `main`; this PR is stacked on Phase 2.

## 6. Tests added

- Public landing asserts the companion preview region is present without mounting the authenticated workspace.
- Hero integration asserts the existing `.avatar-stage` mounts when the preview enters view.
- Reduced-motion test asserts the static accessible preview is used and no WebGL canvas is mounted.
- Simulated WebGL failure test verifies truthful landing-specific fallback text and accessible labeling.
- Existing route/history/workspace tests remain in place.

## 7. Phase 3 exit criteria

- [x] Landing hero composition includes the existing Companion3D renderer via an isolated adapter.
- [x] Renderer implementation remains untouched and under WS-01 ownership.
- [x] Responsive hero styles are scoped to the landing.
- [x] Reduced-motion and existing no-WebGL fallback paths are respected.
- [x] Browser tests cover renderer mount and reduced-motion behavior.
- [ ] Exact-head CI, TypeScript build, Playwright and accessibility checks pass.
- [ ] Rendered desktop/mobile visual review is completed.
- [ ] WS-01 generated asset/manifest contract is available and integrated after its independent acceptance.

**Phase decision:** implementation is in place. Phase 3 is not accepted until exact-head automated checks pass. Final character asset and cross-workstream visual acceptance remain separate dependencies.
