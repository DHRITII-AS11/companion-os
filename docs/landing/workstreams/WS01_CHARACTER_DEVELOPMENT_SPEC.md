# WS-01 — Character Development Specification (Phase 0 Baseline)

**Status:** Baseline specification for Phase 1 planning; not an implementation or visual acceptance.  
**Source of requirements:** Chat 01 workstream mandate and the existing Companion OS repository audit.  
**Existing pipeline to extend:** `assets/blender/create_companion.py`, `assets/blender/render_character_timeline.py`, `frontend/src/components/Companion3D.tsx`, and Character Studio export services.

## 1. Product identity

Build one persistent, recognisable digital-human identity for Companion OS. The same identity must be reusable across the public landing page, Intelligence Hub, Academy tutor, Engineering assistant, Creator Studio, productivity and agent-execution experiences.

The character must be more than a static model or a looped animation. It must visually communicate externally supplied interaction and agent states while leaving reasoning, tool selection, authentication and speech generation to their owning workstreams.

## 2. Visual direction

| Attribute | Requirement |
|---|---|
| Character | Human-like digital companion |
| Gender presentation | Feminine |
| Style | Realistic / semi-realistic digital human; avoid a robotic or excessively cartoonish appearance |
| Face | Natural, consistent facial proportions and readable expressions |
| Eyes | Expressive, with natural blinking and gaze movement |
| Hair | Detailed but browser-performance-conscious |
| Clothing | Futuristic professional attire, deforming cleanly during gestures |
| Palette | Electric blue and cyan, deep navy, subtle violet accents |
| Lighting | Controlled holographic rim/key lighting; preserve facial readability |
| Environment | Compatible with the dark holographic landing environment |
| Personality conveyed visually | Intelligent, approachable, confident, professional, curious and reliable |

The repository's existing generator defaults to a stylized/anime character. That is a known visual gap, not an approved final direction. Do not silently treat the starter output as visually accepted.

## 3. Identity invariants

Across all animations, screen sizes and product modules, preserve:
- Facial identity and proportions.
- Hair silhouette and colour.
- Clothing design and material palette.
- Body proportions.
- Eye appearance.
- Material response and overall colour identity.

A reduced-detail mobile profile may simplify geometry, hair and effects, but it must remain recognisably the same character. Do not introduce alternate unrelated avatars for different modules.

## 4. Required behaviour

### Core facial behaviour
- Neutral, listening, thinking, friendly/happy, curious, confident, concerned, surprised, acknowledging and successful-completion expressions.
- Natural blink and eye-direction control.
- Smooth expression transitions without facial distortion.
- Mouth/jaw motion driven by the agreed speech/viseme timing interface.

### Core body behaviour
- Natural idle breathing and subtle posture motion.
- Greeting/wave, listening, thinking, speaking, explaining, presenting, pointing, acknowledging and success/failure reactions.
- Hand poses for open-palm explanation, point and presentation.
- Animation blending and interruption without abrupt snapping.

### State-driven behaviour
The character consumes the approved shared state/event contract. It does not infer or invent the agent's internal state.

Expected state vocabulary from the workstream mandate includes idle, greeting, listening, understanding, thinking, planning, speaking, executing, approval-required, verifying, completed, failed and interrupted. The final contract must be agreed with Chat 00 and the owning workstreams before integration.

## 5. Technical baseline and constraints

- Authoring: Blender 4.x, extending the existing procedural generator and renderer.
- Browser rendering: existing Three.js `0.187.0` integration and `GLTFLoader`.
- Asset interchange: GLB/glTF initially; VRM is optional and requires a demonstrated requirement before adding dependencies.
- Frontend integration: extend the existing `Companion3D.tsx` viewer and Character Studio export/load flow; do not create a second renderer.
- Delivery profiles: high-quality desktop and lightweight mobile profiles may share identity, state and animation interfaces.
- Fallback: preserve usable text/voice interaction if WebGL or 3D asset loading fails.
- Performance: measure model size, triangles, texture memory, draw calls, frame rate and load time on actual target devices before claiming acceptance.
- Licensing: record provenance and usage rights for every externally sourced model, texture, rig, animation or sound. Resolve repository and generated-asset commercial-use posture before release.

## 6. Ownership boundaries

WS-01 owns character geometry, rig, facial controls, animation mapping, GLB export validation and the visual rendering component.

WS-01 consumes, but does not implement:
- Agent reasoning/planning/tool execution (AI Intelligence workstream).
- Speech recognition, TTS and audio generation (Voice workstream).
- Landing layout, navigation and responsive page composition (Landing UI workstream).
- Dynamic card data/selection (Cards workstream).
- Authentication, guest access and permissions (Guest/Auth workstream).
- Cross-workstream release orchestration and final regression acceptance (Master Control / Integration QA).

## 7. Acceptance principle

A successful Blender script run or a model that merely renders is not sufficient. Final acceptance requires visual review against the approved reference, verified rig and facial deformation, natural animation, state/event integration, actual speech synchronisation, desktop/mobile performance evidence, browser coverage, fallback behaviour and asset licence documentation.

**Phase 0 baseline only:** this specification defines what Phase 1 must implement and validate. It does not claim that these capabilities currently exist or have passed acceptance.
