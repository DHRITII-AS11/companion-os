# Sakura Glass — Companion Academy

## Product identity

**Sakura Glass — Quiet Intelligence.** The Academy combines a Japanese-inspired ambient visual language with professional technical workspace ergonomics. Sakura is an atmospheric layer; content hierarchy, contrast, code readability and task clarity take precedence.

Core qualities: elegant, minimal, atmospheric, technical and precise.

## Visual system

- Sakura Night: obsidian `#111016`, deep plum `#211B29`, dusty rose `#B985A5`, lavender `#AAA0CB`, blush `#E8C9D5`, sage `#A8C8B8`.
- Sakura Day: pearl `#F4EEF2` and warm near-white surfaces with the same accents.
- Restrained translucent surfaces, fine borders, soft ambient shadows and controlled blur.
- Accent palette and glass opacity are adjustable in the Academy Theme Studio. Settings persist in browser local storage.
- Atmosphere is concentrated in the Academy shell and hero surfaces. Technical editors and dense content remain readable and visually restrained.

## Academy destinations

1. Overview — learning continuation, pathways, adaptive next actions and contextual mentor entry.
2. Learning Universe — API-backed learning pathways and skill nodes, progression evidence and prerequisite states.
3. Study Studio — existing seven-stage Academy skill workflow, course/lesson library and Knowledge Library.
4. Visual Lab — interactive binary-search trace with editable target, step controls, low/mid/high state and complexity context. The component is designed as a starting host for subject-specific simulations; it does not claim every planned simulation has been authored.
5. Practice Hub — exercise modalities and hand-off to the existing Engineering Arena.
6. Revision Center — evidence-weighted weakness signals and non-punitive retention refresh requests through the existing Academy Intelligence API.
7. Project Forge — existing project roadmap, workspace, milestones and project lifecycle.
8. Proof of Skill — existing evidence aggregation and Markdown export.
9. Theme Studio — Sakura Night/Day, rose/lavender/sage/blush accents and glass-opacity control.

## Existing engines reused

- Academy paths, seven-stage skill progression, prerequisites and evidence.
- Course/lesson repository and Knowledge Library.
- Engineering Arena and isolated code execution boundaries.
- Academy Intelligence: evidence-weighted capability, weakness signals and retention refreshers.
- Mission Control, Project Forge and Proof of Skill workflows.
- Contextual mentor/tutor endpoints and browser speech features already present in the application.

## State and persistence

- Learning progress, evidence, projects and skill intelligence remain backend-persisted through existing APIs.
- Selected pathway/skill uses the existing session-storage behavior in Study Studio.
- Theme appearance preferences are local to the browser via `localStorage` keys `companion-sakura-mode`, `companion-sakura-accent` and `companion-sakura-glass`.

## Verification and known boundaries

- Backend regression suite: 129 tests passed after the UI integration.
- Python compilation passed for backend application and Blender scripts.
- TypeScript transpilation/syntax checks passed for the changed App, SakuraAcademy and AcademyWorkflows components.
- Full TypeScript type-check and Vite production build are **not verified**: frontend dependencies were absent and `npm install --no-audit --no-fund` timed out in this environment.
- Browser visual QA, responsive interaction QA and accessibility audit remain to be performed on the target machine.
- Visual Lab currently ships a functional binary-search experiment; other planned subject simulations remain an expansion area, not a completed claim.
- AI model tutoring remains provider/local-model configuration dependent; deterministic/local workflows remain available where implemented.
