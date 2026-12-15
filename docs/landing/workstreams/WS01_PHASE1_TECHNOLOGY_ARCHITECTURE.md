# WS-01 — Phase 1 Technology Selection and Architecture

**Workstream:** WS-01 — 3D Companion Character  
**Phase:** 1 — Technology Selection and Architecture  
**Status:** IN PROGRESS — architecture baseline and automated Blender/GLTFLoader proof-of-concept verified; actual WebGL rendering, device/performance validation and cross-workstream approval remain open.  
**Branch:** `feat/ws01-phase1-3d-technology-architecture`  
**Baseline:** Existing Companion OS main-branch implementation inspected before Phase 1 work.

## 1. Phase 1 objective

Select a technology stack and define the architecture for one persistent, realistic/semi-realistic digital-human companion across the Companion OS landing experience and application modules.

Phase 1 must resolve the principal engineering choices before character modelling work begins:
- Character authoring and rigging tool.
- Runtime rendering engine and asset interchange format.
- Facial animation, body animation and speech synchronisation approach.
- Desktop/mobile delivery strategy.
- Integration contract with landing UI, intelligence, voice and card workstreams.
- Asset build, validation, versioning and performance strategy.

This phase deliberately builds on existing repository capabilities. It must not introduce a parallel avatar renderer, character persistence system or export pipeline.

## 2. Decisions

### ADR-WS01-001 — Character authoring: Blender 4.x

**Decision: SELECTED.**

Use Blender 4.x as the canonical authoring and rigging environment. Keep editable `.blend` source scenes and use scripted generation where repeatability is useful.

Rationale:
- Existing repository already has `assets/blender/create_companion.py` and `assets/blender/render_character_timeline.py`.
- Existing backend Character Studio export service invokes Blender through `BLENDER_BIN`.
- Blender supports mesh authoring, armatures, skin weights, facial shape keys, actions, materials, camera/lighting and GLB export in one pipeline.
- No new authoring runtime is needed.

Constraints:
- The existing script currently creates a procedural stylized starter model. It is not accepted as the final realistic character.
- Blender execution, topology, skin deformation, facial quality and export must be validated on a machine with Blender installed.
- External models, textures, rigs and animations require documented provenance and compatible commercial-use rights.

Alternatives considered:
- Manual-only DCC workflow: rejected as the sole workflow because it weakens reproducibility and profile-driven export.
- Three.js procedural geometry as the canonical character: rejected because it is unsuitable as the primary high-quality sculpt/rig authoring environment.
- A new proprietary/hosted character generator: deferred due to vendor dependency, identity/data concerns and the existing Blender investment.

### ADR-WS01-002 — Browser renderer: existing Three.js

**Decision: SELECTED.**

Retain the existing imperative Three.js renderer in `frontend/src/components/Companion3D.tsx`.

Rationale:
- Three.js `0.187.0` is already pinned in `frontend/package.json`.
- Existing viewer already owns WebGL scene lifecycle, GLTFLoader, AnimationMixer, morph target updates, blink, expression and audio-related viseme behaviour.
- Existing main application and Character Studio both consume this component.
- The initial Phase 1 goal is a single stable avatar runtime, not a frontend rendering-framework migration.

Alternatives considered:
- React Three Fiber / Drei: not selected. They are not current dependencies and would introduce a second rendering abstraction without a demonstrated need.
- Babylon.js: not selected because it duplicates an already integrated renderer and loader path.
- Hosted real-time avatar SDK: deferred because it adds service, cost, privacy and licensing dependencies and is not required for the first architecture.

Reconsider only if a measured Three.js limitation blocks a required capability.

### ADR-WS01-003 — Asset interchange: GLB/glTF 2.0

**Decision: SELECTED.**

Use binary glTF (`.glb`) as the default deployable runtime asset, with editable `.blend` files retained as authoring sources.

Required GLB content:
- Meshes and PBR materials.
- Skeleton/skin and vertex weights.
- Facial morph targets for visemes and expressions.
- Named animation clips for idle and core gestures.
- Texture assets embedded where practical.
- Consistent naming and stable character identity metadata in a companion manifest.

Do not introduce VRM as the default format in Phase 1. The current application imports GLB/glTF directly and has no three-vrm dependency or tracked VRM asset. VRM may be evaluated later if a specific interoperability requirement justifies it.

### ADR-WS01-004 — Facial animation: morph targets

**Decision: SELECTED.**

Use glTF morph targets for facial expression, visemes and blink where supported by the authored model. Preserve the existing naming convention as the initial compatibility baseline:
- `viseme_aa`
- `viseme_ee`
- `viseme_oh`
- `viseme_fv`
- `viseme_mbp`
- `viseme_rest`
- `smile`, `happy`, `sad`, `angry`, `surprised`, `thinking`
- Blink target(s), with exact exported names recorded in the asset manifest.

The current procedural generator and viewer have partial support for this convention. The next implementation must verify exported target names and actual deformation rather than assuming the current code proves the final asset works.

### ADR-WS01-005 — Body animation: skeletal clips

**Decision: SELECTED.**

Use a named armature with exported glTF animation clips. Use Three.js `AnimationMixer` for playback, blending and interruption.

Required baseline clips:
- `idle`
- `greeting_wave`
- `listening`
- `thinking`
- `speaking`
- `explaining`
- `presenting`
- `pointing`
- `acknowledge`
- `success`
- `concerned`

These are target clip names for the Phase 2+ asset contract. The existing generator's starter actions (idle/wave/present/point/think/talk) will be mapped or renamed only after export inspection. Do not claim these final clips already exist.

### ADR-WS01-006 — Voice synchronisation: timestamped viseme cues

**Decision: SELECTED.**

The renderer consumes timestamped viseme cues from the Voice/Character Studio speech pipeline. It must not attempt to reconstruct accurate phoneme timing from plain text when audio timing is available.

The repository already has:
- Browser speech boundary approximation.
- Estimated phonemizer/grapheme cues.
- Optional Montreal Forced Aligner integration for forced audio/transcript alignment.
- Audio-clock viseme playback in the viewer.

Architecture must distinguish cue provenance:
- `forced_alignment`: phone intervals aligned to supplied audio/transcript using configured aligner.
- `estimated_phoneme`: phonemizer-based estimates.
- `estimated_grapheme`: text-derived fallback estimates.
- `browser_boundary`: browser speech boundary events; approximate and browser-dependent.

Only timestamped cues are treated as authoritative animation timing. Estimated/browser cues must be labelled as such in diagnostics and tests.

### ADR-WS01-007 — Frontend integration: one reusable viewer

**Decision: SELECTED.**

Retain `Companion3D.tsx` as the single 3D rendering component. Integrate it through a stable typed event/API contract. The landing page may provide a different layout/container, but must not create a second renderer or duplicate model-loading and animation logic.

### ADR-WS01-008 — Persistence and asset storage

**Decision: SELECTED.**

Reuse Character Studio's existing Resource-backed character/profile lifecycle and `backend/storage/character_studio/` storage root. Do not create a parallel database table or asset storage service during Phase 1.

Generated binaries remain deployment/runtime assets rather than committed source binaries by default. The repository must track:
- Authoring scripts.
- Asset manifest/schema.
- Build/validation scripts.
- Documentation and tests.
- Small approved fixtures only when their licensing and size are appropriate.

A production deployment must define persistent volume, backup, access control and asset-retention policy for generated character assets.

## 3. Target architecture

```mermaid
flowchart LR
  subgraph Authoring["Authoring and build"]
    Profile["Character profile / approved reference"]
    Blender["Blender 4.x scene, mesh, rig, shape keys, actions"]
    Export["GLB export + asset manifest"]
    Validate["Automated structural validation + visual review"]
    Profile --> Blender --> Export --> Validate
  end

  subgraph Backend["Existing backend services"]
    Studio["Character Studio API / Resource profile"]
    Storage["Persistent character asset storage"]
    Voice["Voice and alignment services"]
    Studio --> Storage
    Voice --> Studio
  end

  subgraph Browser["Browser runtime"]
    State["Shared Companion state/events"]
    Viewer["Companion3D.tsx"]
    Loader["GLTFLoader"]
    Mixer["AnimationMixer"]
    Morph["Morph-target / blink controller"]
    Renderer["Three.js renderer"]
    State --> Viewer
    Viewer --> Loader
    Loader --> Mixer
    Loader --> Morph
    Mixer --> Renderer
    Morph --> Renderer
  end

  Export --> Storage
  Storage --> Loader
  Studio --> State
  Voice --> State
```

### Runtime responsibilities

| Layer | Responsibility | Must not own |
|---|---|---|
| Blender authoring | Character geometry, materials, rig, shape keys, clips, export | Agent reasoning or live UI state |
| Asset manifest | Identity/version, asset URLs, clip and morph names, compatibility metadata | User credentials or private conversation content |
| Character Studio backend | Profile/version persistence, secure asset access, export job lifecycle | Browser rendering |
| Voice workstream | Speech/audio generation and timestamped cue provenance | 3D animation implementation |
| Intelligence workstream | Agent state and intent events | Character geometry and renderer internals |
| Landing/UI workstream | Layout, responsive container, accessibility and page composition | Duplicate renderer or model state machine |
| Companion3D | Load model, render, map approved state/cues to clips/morphs, fallback | Tool execution, authorization or independent agent reasoning |

## 4. Versioned asset manifest contract

The following is the proposed manifest shape for Phase 2 asset production. It is a design contract, not a claim that the current backend emits it yet.

```json
{
  "schema_version": "1.0",
  "character_id": "companion-primary",
  "character_version": "1.0.0",
  "asset": {
    "format": "glb",
    "uri": "character.glb",
    "sha256": "<sha256>",
    "bytes": 0
  },
  "identity": {
    "style": "realistic_semi_realistic",
    "palette": ["#071A35", "#12C8E8", "#596BFF"],
    "identity_locked": true
  },
  "rig": {
    "skeleton": "CompanionRig",
    "root_bone": "root"
  },
  "morph_targets": {
    "viseme_aa": "viseme_aa",
    "viseme_ee": "viseme_ee",
    "viseme_oh": "viseme_oh",
    "viseme_fv": "viseme_fv",
    "viseme_mbp": "viseme_mbp",
    "viseme_rest": "viseme_rest",
    "blink": "blink"
  },
  "animations": {
    "idle": "idle",
    "greeting_wave": "greeting_wave",
    "listening": "listening",
    "thinking": "thinking",
    "speaking": "speaking",
    "explaining": "explaining",
    "presenting": "presenting",
    "pointing": "pointing",
    "acknowledge": "acknowledge",
    "success": "success",
    "concerned": "concerned"
  },
  "provenance": {
    "authoring_tool": "Blender 4.x",
    "source_scene": "companion.blend",
    "external_assets": [],
    "licence_review": "required_before_release"
  }
}
```

Contract rules:
- Manifest schema is versioned independently from the frontend release.
- Missing optional clips/morphs must degrade gracefully; missing required identity or asset integrity metadata must fail validation.
- Runtime must not trust a manifest-supplied arbitrary external URL. Asset URLs must be same-origin or pass the application's explicit trusted-origin policy.
- Asset hash and byte size are verified by build/CI and may be checked on retrieval.
- No secrets, user content, access tokens or private profile data are embedded in the GLB or manifest.

## 5. Cross-workstream event contract

The existing application currently uses these browser events:
- `companion-load-model`
- `companion-speak`
- `companion-interrupt`
- `companion-voice-activity`
- `companion-speech-cue`

Phase 1 retains them for backward compatibility but defines a versioned envelope for future cross-workstream integration. The new contract is proposed as `companion:state.v1`, `companion:speech.v1` and `companion:interrupt.v1`.

### State payload

```ts
// WS-01 presentation states align with the frozen Landing v1.0.0 contract
// (docs/landing/CONTRACT_DECISIONS.md, COS-C06).
type CompanionState =
  | "idle" | "listening" | "planning" | "working"
  | "awaiting_approval" | "speaking" | "degraded" | "error";

type CompanionStateEventV1 = {
  version: 1;
  event_id: string;
  occurred_at: string;
  source: "intelligence" | "voice" | "ui" | "system";
  state: CompanionState;
  // Additive renderer adapter lineage fields. When task-scoped, all are required.
  task_id?: string;
  sequence?: number;
  status_version?: number;
  correlation_id?: string;
  emotion?: "neutral" | "friendly" | "happy" | "curious" | "confident" | "concerned" | "surprised" | "thinking";
  gesture?: "idle" | "wave" | "listen" | "think" | "explain" | "present" | "point" | "acknowledge" | "success";
};
```

### Speech payload

```ts
type VisemeCueV1 = {
  at_ms: number;
  duration_ms: number;
  viseme: "aa" | "ee" | "oh" | "fv" | "mbp" | "rest";
};

type CompanionSpeechEventV1 = {
  version: 1;
  event_id: string;
  occurred_at: string;
  correlation_id?: string;
  text?: string;
  language?: string;
  audio_url?: string;
  cue_source: "forced_alignment" | "estimated_phoneme" | "estimated_grapheme" | "browser_boundary";
  visemes: VisemeCueV1[];
};
```

### Contract alignment with Landing v1.0.0

The Landing v1.0.0 contract baseline is maintained by Chat 00 in PR #39. WS-01 does not define a competing task/event API. The companion state is a presentation projection derived from authoritative task snapshots and task events:

| Landing task state / event | Companion presentation state |
|---|---|
| `accepted`, `planning`, `task.plan.proposed` | `planning` |
| `executing`, `verifying`, step started/progress/completed | `working` |
| `awaiting_approval`, `task.approval.required` | `awaiting_approval` |
| assistant audio playback / response narration | `speaking` |
| `task.degraded` or a permitted safe fallback | `degraded` |
| `failed`, `rejected`, `cancelled` | `error` or `idle` according to terminal presentation policy |
| no active task | `idle` |

The avatar must never author task status, event sequence, approval state or execution outcome. Fine-grained statuses such as `completed`, `failed`, `verifying` and `interrupted` remain task/event semantics, not additional companion-state enum values. The state adapter consumes the server-authoritative snapshot/event stream described by `docs/landing/API_CONTRACTS.md`; it does not replace that transport.

WS-01 speech cues retain the `cue_source` values in the shared contract (`forced_alignment`, `estimated_phoneme`, `estimated_grapheme`, `browser_boundary`). `companion:speech.v1` is a renderer-facing presentation adapter, not a new landing API event envelope. It must preserve source provenance and correlation with the corresponding task/audio interaction.

**Conformance status:** the shared v1.0.0 baseline is frozen by Chat 00 (PR #39). `Companion3D.tsx` consumes renderer-facing `companion:state.v1`, `companion:speech.v1` and `companion:interrupt.v1` envelopes. Task-scoped state envelopes carry additive `task_id`, per-task `sequence` and authoritative `status_version` lineage; the renderer rejects duplicate IDs, stale sequence/version updates and sequence gaps (emitting `companion:state.reconcile.v1` on a gap). Interrupt only cancels playback and never sets task state. RFC3339 UTC timestamps are checked at the adapter boundary. The shared Landing API status/event stream remains authoritative; Chat 03 must confirm the producer binds these adapter fields to the authoritative snapshot/event sequence. Formal Voice, Intelligence and Landing UI sign-off remains outstanding.

### Event rules

- State events describe externally determined application/agent state; the avatar maps state to animation and does not infer agent success/failure.
- Events are validated at the frontend boundary; unknown versions and invalid enum values are ignored with diagnostics.
- `event_id` is unique per event; `correlation_id` links state and speech events belonging to one interaction.
- Timestamps are ISO-8601 UTC; viseme offsets are milliseconds from the start of the corresponding audio asset.
- A new speech event interrupts/replaces the previous speech timeline according to explicit playback policy.
- Interrupt cancels active speech/audio, clears scheduled cues and returns the playback pose to a safe listening/idle pose; it MUST NOT change the task-state projection. Only a task-state event/snapshot may update `companionState`.
- Task-scoped state adapter events must include `task_id`, monotonically increasing per-task `sequence` and authoritative `status_version`. Duplicate IDs/sequences and regressing versions are ignored; sequence gaps trigger `companion:state.reconcile.v1` so the owning task client can fetch the authoritative snapshot and replay from its cursor. The adapter does not create a second task stream.
- Reduced-motion and no-WebGL modes must not block the underlying chat or agent workflow.
- The Intelligence, Voice and Landing UI workstreams must review this contract before production coupling is implemented.

## 6. Desktop and mobile delivery profiles

Use one canonical identity and one manifest, with build-time asset variants only if measurements prove the single GLB cannot meet device budgets.

Initial engineering budgets (targets to validate, not current measurements):

| Metric | Desktop target | Mobile target |
|---|---:|---:|
| Sustained frame rate | 60 FPS | 30 FPS minimum |
| Initial GLB transfer | <= 15 MB | <= 8 MB |
| Texture max dimension | <= 2048 px | <= 1024 px |
| Draw calls | <= 100 | <= 60 |
| Visible character render scale | High | Medium/low |
| Post-load interaction | No blocking | No blocking |
| Fallback | Static/2D companion or accessible avatar card | Same |

Optimization sequence:
1. Remove hidden/unused meshes and materials.
2. Reduce polygon count while preserving silhouette and face quality.
3. Atlas and compress textures; evaluate KTX2/Basis only after measuring device support and build tooling.
4. Use mesh LODs or separately generated mobile profile if the measured GLB exceeds budget.
5. Avoid per-frame allocations; reuse vectors/materials and dispose replaced model resources.
6. Pause or throttle rendering when the viewer is not visible, subject to animation/audio state.
7. Respect `prefers-reduced-motion`, device capability and WebGL context loss.

## 7. Security, privacy and licensing requirements

- Load character assets only from authenticated application routes or explicitly approved same-origin static paths.
- Verify file signatures, MIME type, maximum upload size and asset hash; do not trust file extensions.
- Validate character/profile ownership on every backend export, download and update route.
- Never include user prompts, chat transcripts, API keys or personal data in asset metadata.
- Avoid remote asset/CDN dependencies until domain trust, CORS, cache invalidation and licensing are reviewed.
- Record source and licence for every external mesh, texture, animation, font or audio asset.
- Repository metadata currently reports no selected licence. Commercial redistribution approval remains a release blocker until resolved.

## 8. Phase 1 implementation sequence

| Step | Deliverable | Acceptance evidence | Status |
|---|---|---|---|
| 1. Inventory and reuse boundary | Phase 0 audit | Audit/spec committed; PR #35 integration and review remain open | Complete — deliverable committed, not merged |
| 2. Select authoring, renderer and asset format | ADRs 001–003 | Explicit decision and alternatives recorded | Complete |
| 3. Select animation and speech strategy | ADRs 004–006 | Morph-target, skeletal and cue contracts recorded | Complete |
| 4. Define system architecture and ownership | Architecture diagram and responsibility matrix | No duplicate renderer/backend/voice ownership | Complete |
| 5. Define asset manifest and event envelopes | Versioned contract draft | Schema and validation rules documented | Complete — v1 renderer event adapter implemented and Playwright-tested; cross-workstream review/sign-off pending |
| 6. Define desktop/mobile performance budgets | Target matrix | Metrics and measurement sequence documented | Complete — budgets provisional |
| 7. Build technical proof-of-concept | Generate a real GLB using Blender; inspect manifest, clips and morph targets; load it in existing viewer | Blender logs, GLB structural report, browser loader acceptance and retained CI artifacts | COMPLETE — Blender GLB + manifest validated; generated asset loads through the existing viewer and the Playwright matrix passes Chromium/SwiftShader, Firefox, WebKit, Pixel 7 and iPhone 13 emulation; physical-device GPU/performance and visual QA remain open |
| 8. Review cross-workstream contracts | Chat 00 + Voice + Intelligence + UI review | Accepted contract or recorded changes | IN PROGRESS — shared baseline frozen by Chat 00 PR #39; WS-01 adapter and automated conformance tests implemented; formal Voice, Intelligence and Landing UI sign-off pending |
| 9. Phase 1 gate | Signed architecture and successful proof-of-concept | All mandatory evidence attached to PR | BLOCKED — WebGL/device/performance evidence and cross-workstream approval outstanding |

## 9. Proof-of-concept test plan

The next Phase 1 task must run on a host with Blender 4.x and a supported browser.

### Asset build
- [ ] Record Blender version and operating system.
- [ ] Run existing `create_companion.py` without modifying its source initially.
- [ ] Confirm non-empty `.blend` and `.glb` outputs.
- [ ] Record exit code, logs, file size and SHA-256.
- [ ] Inspect GLB structure: scenes, meshes, materials, textures, skins, joints, animations and morph target names.
- [ ] Verify no broken external texture references.
- [ ] Inspect armature deformation and facial shape keys in Blender.

### Browser integration
- [ ] Load the generated GLB through existing `Companion3D.tsx`.
- [ ] Verify camera framing, material appearance, orientation and scale.
- [ ] Play every exported animation clip and verify transitions/return to idle.
- [ ] Exercise every required morph target and verify no facial mesh tearing.
- [ ] Play real audio with timestamped cues and inspect mouth/audio alignment.
- [ ] Interrupt playback and verify audio/cues/actions are cancelled.
- [ ] Replace the model repeatedly and check for renderer/memory leaks.
- [ ] Test WebGL unavailable/context-lost fallback.

### Device and accessibility
- [ ] Desktop Chromium smoke test.
- [ ] Firefox and Safari/WebKit smoke test.
- [ ] Android browser smoke test.
- [ ] iOS Safari smoke test.
- [ ] Record frame rate, load time, transfer size and memory observations.
- [ ] Verify reduced-motion preference and keyboard/screen-reader fallback.

No item in this section is marked complete by documentation alone.

## 10. Verified proof-of-concept evidence — 2026-12-15

Latest verification on the current Phase 1 head:
- Latest verified implementation commit: `0738234129db73fc0c61a9c335e76f34dc0eb245`.
- GitHub Actions run [49476609309](https://github.com/DHRITII-AS11/companion-os/actions/runs/49476609309): `companion-glb`, `backend-tests` and `frontend-build` all **SUCCESS**.
- Baseline browser/accessibility suite: **28 passed**; dedicated generated-GLB viewer suite: **5 passed** across Chromium + SwiftShader, Firefox, WebKit, Pixel 7 Chromium emulation and iPhone 13 WebKit emulation.
- Backend suite including live sandbox isolation, real OCR, SQLite tests and PostgreSQL migration integration: **SUCCESS**; frontend production build: **SUCCESS**.
- The generated-GLB matrix asserted model loading, skinned meshes, required morph targets and animation clips, gesture/state/speech/interrupt events, cue provenance/correlation, invalid/duplicate event rejection, reduced motion, interruption and narrow/mobile viewport behavior. Physical devices and GPU performance were not tested.


GitHub Actions run [49468720496](https://github.com/DHRITII-AS11/companion-os/actions/runs/49468720496) completed the following jobs successfully:
- `companion-glb`: Blender 4.0.2 on Ubuntu 24.04 generated the editable scene and GLB; structural validation and manifest generation passed.
- `frontend-build`: all 28 baseline browser tests passed; the dedicated generated-GLB Character Studio viewer test passed (1/1); frontend build passed.
- `backend-tests`: passed.

Recorded asset evidence:
- GLB size: **1,546,152 bytes**.
- SHA-256: `587edd799d45e2f57f62ac8441c64ca4196b03cb53e18b846008ee9a3d1f83cf`.
- Structural report: **23 meshes, 1 skin, 6 named animation clips, 13 morph targets**.
- Animation clips: `Companion_Idle`, `Companion_Point`, `Companion_Present`, `Companion_Think`, `Companion_Wave`, `Companion_Talk_Demo`.
- Morph targets include all six required visemes plus `blink`, `smile`, `happy`, `sad`, `angry`, `surprised` and `thinking`.
- Manifest generation passed and records the asset hash, byte size, rig, morph targets, animation aliases and procedural provenance.

Retained CI artifacts (7-day retention):
- `ws01-phase1-companion-glb-ffa6d289b1e0f308aa46c1de764406f361aa7aa6` — GLB, editable `.blend` source and generated `manifest.json`.
- `ws01-phase1-browser-evidence-ffa6d289b1e0f308aa46c1de764406f361aa7aa6` — Playwright browser evidence, including screenshot/trace output.

**Important limitation:** The baseline cross-workstream Chromium suite exercises and passes the no-WebGL fallback cases (those test pages emit expected WebGL context creation errors). The dedicated WS-01 Playwright project launches Chromium with SwiftShader software WebGL enabled; on the latest green run it asserted `data-webgl-available=true`, loaded the generated GLB through the existing Character Studio viewer, verified a non-zero SkinnedMesh count, required animation/morph-target names, gesture requests, reduced-motion handling, interruption, and a narrow mobile viewport. This is browser-level software-rendered proof-of-concept evidence, not physical GPU profiling or a substitute for visual review on representative desktop, Android and iOS devices. Performance targets remain provisional and have not been benchmarked.

The current generated character remains a procedural stylized proof-of-concept, not the approved final realistic/semi-realistic Companion identity.

## 11. Phase 1 exit criteria

Phase 1 may be accepted only when:
1. The selected technologies and alternatives are documented.
2. The architecture and workstream ownership boundaries are agreed.
3. Asset manifest and state/speech event contracts are reviewed by relevant workstreams.
4. A real GLB is generated by the selected Blender version.
5. The GLB structure, rig, morph targets and animation clips are inspected and recorded.
6. The asset loads and animates in the existing Three.js viewer.
7. Desktop/mobile fallback and performance evidence is attached.
8. Licence/provenance is documented for all included assets.
9. CI and relevant existing tests pass on the phase branch.

**Current phase decision:** The technology/architecture design and automated asset-generation/loader proof-of-concept are established. Phase 1 remains IN PROGRESS until visible WebGL rendering, animation/morph playback, desktop/mobile performance/accessibility evidence, licensing review and cross-workstream contract approvals pass. Phase 2 modelling must not start before that gate is accepted.
