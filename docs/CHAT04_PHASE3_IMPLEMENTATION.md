# Chat 04 — Phase 3 Speech Output / TTS Implementation

**Workstream:** Voice, Speech and Multilingual Engineering  
**Phase:** 3 — Local TTS reuse and browser fallback  
**Implementation branch:** `feat/chat04-phase2-voice-runtime`  
**Status:** Chat 04-owned output adapter implemented; exact-head CI and cross-workstream runtime acceptance are tracked separately.

## Scope delivered

- Added `frontend/src/chat04/speechOutput.ts`, a framework-independent adapter over the existing Character Studio speech API.
- Reuses `POST /api/v1/character-studio/avatar/speak` for configured local Piper/eSpeak synthesis; does not add a new backend TTS provider, endpoint, model client or audio store.
- Retrieves generated WAV files through the existing authenticated `GET /api/v1/character-studio/audio/{uuid}.wav` route using the central `frontend/src/api.ts` transport.
- Accepts only the expected same-application Character Studio WAV path; absolute/external URLs and unexpected paths are rejected and never fetched.
- Uses browser SpeechSynthesis only when the backend explicitly reports browser fallback, returns no usable local audio URL, or local audio retrieval/playback is unavailable.
- Does not hide 401/403 authorization failures behind browser fallback.
- Provides cancellable playback sessions, aborts in-flight synthesis/download, pauses and releases active audio, revokes temporary object URLs and ignores late completion after stop.
- Exposes engine, language, duration, viseme/alignment metadata, warnings and fallback reason through callbacks so the avatar/UI owners can consume the data through their approved local integration.
- Added Playwright coverage for local WAV playback, explicit browser fallback, authorization failure, unsafe URL rejection, cancellation and invalid character IDs.

## Existing service contract reused

Request:
```json
{ "character_id": 7, "text": "Hello", "language": "en-IN" }
```

The existing response reports `audio_id`, `audio_url`, `engine`, `language`, `duration_ms`, `visemes`, `alignment_mode`, `warning` and `browser_speech_fallback`. Generated audio is registered through the existing Character Studio resource model and retrieved through the existing protected route.

## Ownership and security boundaries

- No edits to Chat 01 avatar renderer, Chat 02 landing UI, Chat 03 intelligence, Chat 06 identity or Chat 07 integration files.
- No direct browser fetch or second auth transport; all requests use `api.post` / `api.response`.
- No external audio origin is accepted from the synthesis response.
- Existing backend actor/resource authorization remains authoritative.
- Browser fallback remains a browser capability and may be handled by browser-vendor APIs; it is not represented as local synthesis.

## Limitations

- Piper/eSpeak availability and voice quality depend on local runtime binaries/models and configured voice assets.
- The backend currently synthesizes complete WAV assets; this adapter is not chunked/streaming TTS.
- Viseme cues may be phonemizer/grapheme estimates unless MFA is configured. This adapter reports alignment provenance; it does not upgrade estimated cues to forced alignment.
- Physical speaker/headset/browser playback tests remain required.
- Shared avatar cue dispatch and landing UI presentation remain with their respective workstream owners and final integration.

## Verification

Automated Playwright tests are added. Exact-head GitHub Actions must pass before this increment is marked CI-verified.
