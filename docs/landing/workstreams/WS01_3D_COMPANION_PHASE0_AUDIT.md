# WS-01 — 3D Companion Phase 0 Repository and Asset Audit

**Repository:** `DHRITII-AS11/companion-os`  
**Audited ref:** `main`  
**Audited commit:** `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5`  
**Audit branch:** `docs/ws01-3d-companion-phase0-audit`  
**Scope:** Read-only inventory of existing 3D assets, authoring pipeline, runtime integration, dependencies, ownership boundaries and validation evidence.  
**Application code changed by this audit:** None.

## 1. Executive finding

The repository already contains a meaningful 3D Companion foundation. WS-01 must extend and validate that foundation rather than create a parallel avatar stack.

Existing implementation includes:
- A procedural Blender 4.x character generator with a skinned body, named armature, finger chains, facial shape keys, visemes, blink keys and named animation actions.
- A Blender timeline renderer for per-clip 3D animation.
- A React/Three.js viewer that supports GLB/glTF loading, animation actions, morph targets, expressions and speech-related viseme updates.
- A Character Studio workflow that exports profile-driven GLB assets through the backend and loads them into the existing viewer.
- A procedural Three.js fallback character when no authored GLB is loaded or WebGL renderer creation fails.

**Important limitation:** No committed `.glb`, `.gltf`, `.vrm`, `.fbx`, `.blend`, `.obj` or authored texture/HDR asset was found in the audited repository tree. The Blender source scripts are present, but the generated binary asset is not tracked. The repository documentation explicitly describes the generated model as a stylized starter asset, not a bespoke production-quality sculpt, and states that Blender execution/render inspection was not performed in the earlier implementation environment.

Therefore Phase 0 can establish what exists and what is missing; it cannot claim that a final character has already been generated, visually approved, or runtime-validated.

## 2. Repository baseline

| Item | Finding |
|---|---|
| Repository | `DHRITII-AS11/companion-os` |
| Default branch | `main` |
| Audited main SHA | `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5` |
| Repository language metadata | Python |
| Frontend | React 19, TypeScript, Vite |
| 3D runtime | Three.js `0.187.0` |
| GLTF loader | Three.js `GLTFLoader` |
| Character authoring | Blender 4.x Python scripts |
| React Three Fiber | Not declared in `frontend/package.json` |
| three-vrm | Not declared in `frontend/package.json` |
| VRM assets | None found in tracked tree |
| Repository licence | GitHub repository metadata reports no selected licence; no root `LICENSE` file found in audited tree |
| Worktree access | GitHub repository API only; no local Blender/browser/GPU runtime was available through this audit |

The repository already has numerous independent workstream branches and open pull requests. WS-01 must use its own feature branch and must not merge, retarget, or modify unrelated branches.

## 3. Existing asset inventory

### 3.1 Tracked 3D authoring files

| Path | Format | Purpose | Audit assessment |
|---|---|---|---|
| `assets/blender/create_companion.py` | Python/Blender | Generates the starter character, rig, facial keys, animations, `.blend` and GLB export | Reuse and refine; do not replace without a technical reason |
| `assets/blender/render_character_timeline.py` | Python/Blender | Renders timed dialogue clips using the rig, gestures, visemes, expressions and blinks | Existing pipeline; runtime validation outstanding |
| `assets/blender/README.md` | Markdown | Documents generation command, shape-key names and known limitations | Existing authoring instructions |

### 3.2 Generated/binary assets

A recursive tracked-tree inventory found no committed files with these extensions:
- `.glb`, `.gltf`, `.vrm`
- `.fbx`, `.blend`, `.obj`
- `.png`, `.webp`, `.hdr`, `.exr`, `.ktx2`, `.basis`

The root `.gitignore` excludes `*.glb`, `*.blend`, generated character directories and `backend/storage/`. Character Studio documents binary asset storage under `backend/storage/character_studio/` by default. Consequently, runtime-generated character files may exist in a deployment or developer worktree without appearing in Git. This audit cannot inspect those untracked/private runtime files.

### 3.3 Asset quality and licensing

- The Blender README calls the model a procedural starter character, not a bespoke production-quality sculpt.
- The script creates geometry procedurally; no external purchased/downloaded character model was found in the tracked asset tree.
- No third-party model licence or texture licence can be audited because no such binary assets are tracked.
- The repository has no declared project licence in GitHub metadata. Commercial redistribution rights for the repository and generated outputs must be resolved before release; do not assume an open-source licence.
- Generated asset dimensions, polygon/vertex count, texture resolution, file size, compression ratio and actual GLB contents remain **NOT MEASURED** because no generated GLB is committed and Blender was not executed in this audit.

## 4. Existing Blender character implementation

The current generator documents and implements:
- Profile-driven visual properties including palette, hair, eyes, outfit, presentation and style.
- A named armature including root, spine, neck, head, arms, hands, finger chains, thighs, shins and feet.
- Procedural body parts with nearest-segment vertex-group weighting.
- Facial viseme shape keys: `viseme_aa`, `viseme_ee`, `viseme_oh`, `viseme_fv`, `viseme_mbp`, `viseme_rest`.
- Facial expression keys including smile/happy/sad/angry/surprised/thinking.
- Eye blink shape keys.
- Named animation actions/NLA actions for idle, wave, presenting, pointing and thinking.
- GLB and editable Blender scene export.

Known implementation caveats from repository documentation:
- The character is a stylized starter asset, not the approved high-fidelity digital-human reference.
- Blender execution, weight deformation, topology, facial proportions, action export and GLB playback require target-runtime validation.
- The README states the earlier implementation environment did not have Blender installed; current runtime availability was not independently established by this GitHub-only audit.
- Procedural nearest-segment weights and generated facial keys require visual deformation review before production acceptance.

## 5. Existing web integration

### 5.1 `frontend/src/components/Companion3D.tsx`

The existing component:
- Creates a Three.js scene, camera, renderer and lighting directly (imperative Three.js, not React Three Fiber).
- Creates a procedural fallback body/head/eyes/mouth.
- Uses `GLTFLoader` for authored GLB/glTF model loading.
- Uses `THREE.AnimationMixer` and named animation actions when present.
- Applies available morph targets for mouth/viseme and facial-expression changes.
- Handles speech, audio and interruption-related browser events.
- Provides a textual fallback if WebGL renderer creation fails.
- Is reused by both the main application and Character Studio preview.

This is an existing integration surface. Do not create a second avatar renderer or a second GLB-loading component without first proving the existing one cannot meet requirements.

### 5.2 `frontend/src/components/CharacterStudio.tsx`

Existing UI functionality includes:
- Character identity/profile editing and version restore.
- Reference image upload and portrait generation.
- Character GLB export request.
- Loading exported GLB into the existing viewer through the `companion-load-model` event.
- Dialogue/timeline and rendered media workflows.

### 5.3 Frontend dependencies

`frontend/package.json` includes Three.js and its types. It does not currently declare:
- `@react-three/fiber`
- `@react-three/drei`
- `@pixiv/three-vrm` / `three-vrm`

No VRM pipeline should be introduced merely because it appeared as an option in the initial roadmap. First evaluate whether the existing GLB + Three.js implementation is sufficient.

## 6. Backend and runtime integration already present

Relevant existing files:
- `backend/app/character_studio/routes.py`
- `backend/app/character_studio/service.py`
- `backend/requirements-character-studio.txt`
- `backend/tests/test_character_studio_alignment.py`
- `docs/CR26_CHARACTER_STUDIO_IMPLEMENTATION.md`
- `docs/OPERATOR_SETUP.md`

The Character Studio backend:
- Stores persistent character/project metadata using existing Resource records.
- Stores generated binary media under `backend/storage/character_studio/` by default.
- Uses `BLENDER_BIN` (default executable name `blender`) to invoke the existing generator and renderer.
- Exports a profile-customized GLB and saves a Blender source scene.
- Uses a separate portrait rendering fallback.
- Reports optional runtime capabilities such as Blender, FFmpeg, phonemizer and related tools.

Do not create a new character persistence model, asset storage subsystem, export endpoint or render worker without an explicit gap analysis against these existing modules.

## 7. Existing tests and evidence

Evidence found in the tracked repository:
- Backend test: `backend/tests/test_character_studio_alignment.py`.
- Existing Character Studio backend test coverage is described in `docs/CR26_CHARACTER_STUDIO_IMPLEMENTATION.md`.
- Existing frontend E2E file: `frontend/tests/e2e/workstream-4-companion-creator.spec.ts`.
- The main branch has repository CI, but a green repository-wide CI run is not equivalent to visual acceptance of the 3D character.

Not established by this audit:
- Successful Blender generation on the current target runtime.
- GLB structural validation or inspection of exported meshes/materials/skins/morph targets/actions.
- Browser rendering of an authored GLB on Chrome, Firefox, Safari or Edge.
- Android/iOS 3D rendering and fallback acceptance.
- FPS, GPU memory, texture memory, draw calls or download-size measurements.
- Viseme timing accuracy against actual TTS audio.
- Facial/hand/body deformation quality under all required gestures.
- Final reference-image visual approval.

These remain validation tasks, not assumed successes.

## 8. WS-01 ownership and no-duplication boundaries

| Existing owner/surface | WS-01 approach |
|---|---|
| `Companion3D.tsx` | Primary existing viewer integration to audit and extend |
| `CharacterStudio.tsx` | Consume existing profile/export flow; avoid rebuilding editor features |
| `backend/app/character_studio/` | Reuse existing profile, export and render services |
| `assets/blender/` | Extend existing source generator and renderer |
| Agent reasoning/state interpretation | Owned by intelligence workstream; WS-01 consumes approved events |
| Speech recognition and TTS generation | Owned by voice workstream; WS-01 consumes audio/timing/viseme contract |
| Landing layout and responsive composition | Owned by landing UI workstream; WS-01 exposes the viewer interface |
| Dynamic card selection/content | Owned by card workstream; WS-01 consumes presentation/gesture events |
| Cross-workstream release and regression acceptance | Owned by master integration/QA workstream |

Do not modify unrelated backend agent, voice, authentication, card, landing-navigation or database code as part of WS-01.

## 9. Gap register for Phase 1 planning

| ID | Gap | Priority | Evidence needed before implementation/acceptance |
|---|---|---:|---|
| WS01-G01 | No generated GLB/BLEND asset is committed | P0 | Generate via existing pipeline and inspect output |
| WS01-G02 | Current character is explicitly a starter procedural model, not approved final visual identity | P0 | Art review against approved reference |
| WS01-G03 | Blender generation/export has no verified runtime evidence in this audit | P0 | Run Blender 4.x generator and inspect exit status/files |
| WS01-G04 | Rig weights, topology, facial shape keys and gesture deformation are unreviewed | P0 | Blender deformation/animation review |
| WS01-G05 | Authored GLB loading and animation need browser acceptance evidence | P0 | E2E/browser tests with a real generated GLB |
| WS01-G06 | No measured rendering/download performance baseline | P0 | Desktop/mobile profiling |
| WS01-G07 | Existing speech viseme support is not proof of accurate audio alignment | P1 | Compare timed cues against actual audio; coordinate with Voice workstream |
| WS01-G08 | No evidence of mobile browser 3D/fallback acceptance | P0 | Android and iOS browser test matrix |
| WS01-G09 | Repository/asset commercial licence posture is unresolved | P0 release gate | Legal/licensing decision; document generated/external asset provenance |
| WS01-G10 | Existing component API is event-driven and embedded in app; landing reusable state/prop contract needs coordination | P1 | Agree shared contract with master/UI/voice/intelligence workstreams |

## 10. Recommended Phase 1 decision inputs (not Phase 1 implementation)

1. Retain Blender as the authoring/export tool and Three.js as the existing browser renderer unless a measured compatibility gap justifies a change.
2. Keep the current GLB/glTF path as the initial asset contract; evaluate VRM only if a concrete requirement is not covered.
3. Extend `create_companion.py` and `Companion3D.tsx` rather than creating parallel implementations.
4. Generate and inspect the current starter asset first; use that run to establish actual mesh, rig, shape-key, animation and export baselines.
5. Treat the approved high-fidelity reference match as a separate art-quality gate; successful procedural export alone is not visual acceptance.
6. Coordinate shared state, voice timing and card gesture interfaces before adding cross-workstream coupling.

## 11. Phase 0 exit checklist

- [x] Confirmed repository identity, default branch and audited commit.
- [x] Inventoried tracked 3D source assets and checked the complete tracked tree for common model/texture formats.
- [x] Inspected Blender generator and timeline renderer source/documentation.
- [x] Inspected existing Three.js viewer and Character Studio integration.
- [x] Inspected frontend dependencies for Three.js, React Three Fiber and VRM support.
- [x] Inspected backend Character Studio storage/export/runtime boundaries.
- [x] Inspected existing 3D-related tests and documented validation gaps.
- [x] Identified cross-workstream ownership boundaries and explicit no-duplication rules.
- [x] Recorded asset/licensing and runtime verification limitations.
- [x] No application code, database schema, runtime configuration or other workstream files changed.

**Phase 0 — ACCEPTED: repository and asset audit complete.**  
This acceptance is limited to the audit deliverable. It does not mean the final 3D character is complete, the Blender/GLB pipeline has passed runtime validation, the visual reference has been met, or production release gates have passed. Phase 1 has not been started.
