# 3D Companion

Target pipeline: editable Blender-authored stylized 3D mesh/materials → skeletal armature and weighted body mesh → facial blink/viseme blendshapes → reusable animation actions → camera/lighting → GLB export → Three.js runtime.

## Included code

- Three.js renderer with GLB/glTF import, `AnimationMixer`, idle/gesture clip lookup, blink animation, facial morph-target control and audio-clock viseme playback.
- Character generation now uses a stable per-character seed with optional reference-image conditioning. Reference uploads are signature-checked and, when Pillow is installed, decoded and dimension-bounded before storage. Expression and pose reference sheets can be generated and persisted from the same profile.
- `assets/blender/create_companion.py`: Blender 4.x profile-aware starter model generator. It creates a `.blend` source and `.glb` export, with root/spine/neck/head, bilateral arms/hands/finger chains/legs, skinned body, blink shape keys, viseme mouth shape keys and idle/wave/present/point/think/talk actions.
- Character Studio exposes an API action to run the Blender generator when Blender is installed and loads the exported GLB into the viewer.
- Dialogue timeline schema is in `data/dialogue_timeline.schema.json`.

## Runtime verification boundary

The generator is syntax-checked in this environment, but Blender is not installed. The exported model, weight painting, mesh deformation, animation clips and browser playback must be inspected on the target machine. The generated starter is not a final bespoke character sculpt.

The live browser speech boundary animation is approximate. Generated TTS can provide phonemizer/grapheme estimates. An optional Montreal Forced Aligner adapter is now included at `POST /api/v1/character-studio/avatar/align`: upload a PCM WAV and exact transcript to produce phone-interval-derived viseme cues and a TextGrid artifact. Install MFA separately and configure `COMPANION_MFA_BIN`, `COMPANION_MFA_DICTIONARY` and `COMPANION_MFA_ACOUSTIC_MODEL`. This is forced transcript/audio alignment, but it remains dependent on the accuracy and language coverage of the installed MFA acoustic model and pronunciation dictionary.


## Render job lifecycle

Character Studio can queue MP4 renders as persistent `media_job` records. Jobs checkpoint queued/running/completed/failed states and bounded error details. A process restart marks interrupted jobs failed so they can be explicitly retried. The current worker is an in-process FastAPI background task; a multi-process deployment should replace it with a dedicated durable worker/queue service before scaling.

## Browser voice interruption

The companion now accepts a `companion-interrupt` event that cancels active browser speech or pauses the current audio timeline, clears viseme cues and transitions the avatar to a listening/idle state. The built-in push-to-talk flow dispatches this event as soon as interim speech recognition results arrive. Browser speech recognition availability and microphone permissions remain browser-dependent; this is turn-taking interruption support, not a continuously running neural VAD/full-duplex streaming stack.

The browser SpeechRecognition push-to-talk flow also consumes native `onspeechstart` / `onspeechend` events when the browser exposes them, dispatching voice-activity state to the companion. This is browser-provided VAD feedback; it does not claim a custom neural VAD or streaming audio transport.


## Dynamic capability-card interaction

The existing 3D renderer observes the Chat 05 capability explorer's semantic card
markup through delegated pointer, keyboard-focus and activation listeners. Hover and
focus on selectable cards trigger a brief pointing/curious response; activating the
Explore button triggers a present/friendly response. Unavailable cards and cards
without an Explore action are ignored. Leaving the card restores idle presentation.

This is a presentation-only consumer adapter. Chat 05 continues to own card rendering,
catalogue metadata and explorer selection. The renderer does not navigate, authorize,
execute capabilities or change task state. Authoritative task state, voice activity
and reduced-motion preferences take precedence.


## Phase 10 — web application integration

The Companion workspace and Character Studio now use a shared typed browser event
bridge for model import, speech playback, interruption and microphone voice activity.
The bridge preserves the existing renderer event names and payload semantics while
validating model extensions/size and bounding speech envelopes before dispatch. The
Three.js component remains the single owner of WebGL, GLB loading, animation, facial
expressions and viseme playback; application views only send validated commands.

Bridge contract and unit coverage live in `frontend/src/components/companionBridge.mjs`
and `frontend/tests/unit/companionBridge.test.mjs`. See
`docs/WS01_PHASE10_WEB_INTEGRATION.md` for scope and ownership boundaries.
