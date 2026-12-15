# WS-01 Phase 11 — Performance Optimisation

## Implemented
- Bound the renderer drawing-buffer pixel ratio to 1.5 (including resize events) to limit high-DPI GPU fill and memory cost.
- Suspend the animation/render request loop while the document is hidden or the companion stage is outside the viewport; resume with a reset animation clock to avoid a large catch-up delta. Audio playback and authoritative event listeners remain active.
- Track holographic shader uniforms by material and unregister model-owned uniforms when a model is replaced or the component is disposed, preventing stale model references from accumulating.
- Preserve existing model/resource disposal, state projection, speech/viseme playback, reduced-motion handling and single-renderer ownership.
- Added deterministic unit tests for pixel-ratio budgets and render-activity gating.

## Verification
GitHub Actions results are recorded on the PR after the exact phase head completes.

## Scope
No changes to task-state production, audio generation, capability-card behavior or landing-page composition.
