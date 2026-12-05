# CR-26 — Character Studio implementation

## Architecture

`backend/app/character_studio/` is the shared local-first subsystem for persistent character identities, visual generation, voice, dialogue parsing, timeline editing and video production. The same character profile is consumable by the live Three.js Companion and the storyboard/video workflow.

- `service.py`: identity/version lifecycle, procedural SVG portraits, optional Diffusers generation, script parsing, speaker routing, voice synthesis, viseme cue generation, timeline versioning and FFmpeg rendering.
- `routes.py`: validated HTTP boundary for profile CRUD, reference uploads, image generation, Blender export, tutor responses, audio, projects, timeline and exports.
- `assets/blender/create_companion.py`: Blender 4.x profile-driven character generator with a skinned body, armature, bilateral finger chains, facial expression/viseme/blink shape keys and reusable idle/wave/present/point/think NLA actions.
- `assets/blender/render_character_timeline.py`: Blender timeline renderer that animates the rig, facial visemes, expressions, blinks, gestures and scene backgrounds into per-speaker frame sequences.
- `frontend/src/components/CharacterStudio.tsx`: profile editor, image generation/reference upload, live tutor/voice, script editor, storyboard, timeline editor, autosave, undo/redo, version restore and render preview.
- `frontend/src/components/Companion3D.tsx`: GLB/glTF loading, AnimationMixer, blink animation, expression/morph targets and audio-clock viseme playback.

Persistent metadata uses existing SQLAlchemy `Resource` records (`character` and `character_project`). Binary assets are stored under `backend/storage/character_studio/` by default and are excluded from source control.

## Implemented workflows

1. Create, edit, version and restore character profiles. Profiles include style, presentation, age appearance, hair, eyes, outfit, palette, personality, language, voice and role metadata.
2. Upload PNG/JPEG/WebP references with content-type and byte-signature validation and a 12 MB cap.
3. Generate a deterministic SVG portrait without model dependencies, or invoke a configured local Diffusers model for text-to-image/image-to-image generation.
4. Parse multi-scene scripts with `Speaker: text`, `Scene ...`, `Background: ...`, `[emotion=...]` and `[gesture=...]` directives. Character IDs are assigned to speakers in order.
5. Generate speech through local Piper or eSpeak when available; otherwise return a browser-speech fallback contract.
6. Produce phonemizer-derived estimated viseme cues when `phonemizer` is installed, otherwise grapheme-derived cues. These are estimates, not forced audio alignment.
7. Create persistent project timelines, edit clip text/timing/emotion/gesture, autosave, undo/redo in the UI and restore up to 30 timeline snapshots.
8. Render the default MP4 through Blender's rigged 3D pipeline, with separate per-speaker character rigs, gesture actions, facial visemes/expressions/blinks and scene backgrounds. FFmpeg assembles the rendered frames with local synthesized dialogue, WAV audio and SRT subtitles.
9. Export a profile-customized GLB through Blender; the UI loads the result into the Three.js viewer. The SVG portrait renderer remains an explicit 2D fallback mode.
10. Use the selected character as an AI tutor. A configured OpenAI-compatible model receives the character's role/personality/language; without a model, deterministic local chat remains available.

## API

All routes are under `/api/v1/character-studio` and protected by the same local API-token boundary as other application routes.

- `GET /capabilities`
- `GET|POST /characters`
- `GET|PATCH /characters/{id}`
- `GET /characters/{id}/portrait.svg`
- `POST /characters/{id}/references` (multipart image)
- `POST /characters/{id}/generate`
- `GET /characters/{id}/versions`
- `POST /characters/{id}/versions/restore/{index}`
- `POST /characters/{id}/export/glb`, `GET /characters/{id}/character.glb`
- `POST /scripts/parse`
- `GET|POST /projects`, `GET /projects/{id}`
- `GET|PATCH /projects/{id}/timeline.json` (GET), `PATCH /projects/{id}/timeline`
- `GET /projects/{id}/timeline/versions`, `POST /projects/{id}/timeline/restore/{index}`
- `POST /projects/{id}/render` with width/height/fps and `render_mode` (`3d` default, `portrait` fallback)
- `GET /projects/{id}/render.mp4`, `/subtitles.srt`, `/audio.wav`
- `POST /avatar/speak`, `GET /audio/{uuid}.wav`, `POST /tutor/respond`

## Dependencies and local setup

Base Python requirements include Pillow and python-multipart. CairoSVG and heavy optional packages are listed separately in `backend/requirements-character-studio.txt`:

```bash
pip install -r backend/requirements.txt
pip install -r backend/requirements-character-studio.txt
```

Also install local executables as needed:

- eSpeak NG or Piper plus a compatible `.onnx` voice model.
- FFmpeg for audio/video assembly.
- Blender 4.x for GLB generation and default rigged 3D MP4 rendering.
- A local Diffusers-compatible model directory for neural image generation.
- eSpeak backend plus `phonemizer` for phoneme-based *estimated* cue generation.

Set `COMPANION_DIFFUSION_MODEL`, `COMPANION_PIPER_MODEL`, `COMPANION_PIPER_BIN`, `BLENDER_BIN` and optionally `COMPANION_STORAGE_DIR` in `backend/.env`.

## Explicit engineering boundaries

This is implemented code, not a claim that every high-end media capability is already production-equivalent:

- The deterministic fallback portrait is SVG artwork. Neural generation requires user-installed model weights and enough RAM/VRAM. Identity consistency is prompt/reference-conditioned and metadata-backed; it is not a guarantee of perfect face identity across arbitrary diffusion generations.
- The Blender scripts create a stylized starter asset and render rigged body/facial animation. Blender runtime execution and visual inspection must be performed on the target machine; the generated model is a starter character, not a finished production art asset.
- Default MP4 output is rigged 3D per speaker. The explicit portrait fallback uses 2D SVG viseme frames and does not animate a skeletal body.
- Current viseme cue timing is estimated from phonemes/graphemes and distributed across audio duration. It is not a forced aligner and may drift from real speech. Gesture clips use a finite starter action set; complex hand/body choreography and facial blendshape authoring still require Blender-side refinement.
- eSpeak/Piper are local synthesis adapters; voice quality/language coverage depends on installed voices. Browser TTS is only a live fallback and cannot be embedded in an MP4.
- Scene backgrounds are procedural material/world presets. Diffusion background generation, physics, camera cuts and complex object/character interaction are not included in the current deterministic renderer.
- The live tutor is request/response, not continuous full-duplex streaming. It uses the configured model provider only when the existing model credentials are set.
- Undo/redo is available during the editor session; server-side timeline and character profile snapshots persist across sessions.
- MP4 rendering is orchestrated through a persisted in-process job worker. For long projects or multi-worker deployment, move execution to a durable external queue/worker.

## Verification

The backend API tests cover profile creation/edit/version restore, SVG asset retrieval, script parsing, multi-speaker mapping, project/timeline persistence, invalid timeline rejection and speech fallback contracts. Blender, FFmpeg/CairoSVG rendering, Diffusers, Piper/eSpeak and browser rendering must be smoke-tested after the user installs the corresponding runtimes.
