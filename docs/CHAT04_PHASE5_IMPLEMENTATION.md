# Chat 04 — Phase 5 Real-Time Voice Conversation

**Workstream:** Voice, Speech and Multilingual Engineering  
**Phase:** 5 — Real-time voice conversation  
**Implementation branch:** `feat/chat04-phase2-voice-runtime`  
**Status:** Chat 04-owned orchestration increment implemented; cross-workstream integration and runtime acceptance deferred to final acceptance.

## Scope delivered

- Added `frontend/src/chat04/voiceConversation.ts`, a UI- and framework-independent conversation controller.
- Added explicit lifecycle states for listening, transcription, transcript confirmation, intelligence processing, speech output, interruption, pause, disconnect, completion and failure.
- Reused the existing browser SpeechRecognition adapter. Continuous recognition can now be requested without changing the default single-utterance behavior used by existing callers.
- Exposed browser-native `speechstart` / `speechend` activity callbacks as best-effort speech-activity signals.
- Added a configurable speech-end debounce before promoting final recognized text to the confirmation gate; duplicate native end events cannot emit duplicate transcript-ready notifications.
- Final text is never submitted automatically. The caller must explicitly call `confirmTranscript()`; edited text is supported. Capture pauses while the transcript awaits review, then restarts after confirmation or cancellation so adjacent utterances cannot be accidentally combined.
- Added an injected `submitUserText` boundary for the existing Chat 03 / conversation-task path. This module does not create a new API endpoint, task admission route, model client, event schema or task status.
- Added an injected speech-output boundary with explicit stop semantics.
- Implemented barge-in handling: speech activity while the assistant is speaking stops playback and returns control to transcription; speech activity while a response request is in flight aborts that request through `AbortController`.
- Added pause, resume, disconnect, reconnect, stop and disposal handling, including timer/resource cleanup and stale-response suppression.\n- Added bounded exponential retry for transient recognition network/unknown failures; permission/service/device failures stop capture and fail closed.\n- Carries recognition confidence (when provided by the browser) and capture/result timestamps through the conversation transcript snapshot.\n- Preserves Unicode Hindi/Hinglish text through NFC normalization without transliteration.\n- Forwards speech engine/alignment metadata and browser-fallback reasons to the caller so approved avatar/UI adapters can consume them.
- Added Playwright regression coverage for accepted transcript submission, response playback lifecycle, barge-in, in-flight response cancellation, pause/reconnect and confirmation gating.

## Lifecycle

```
idle
  -> listening
  -> transcribing
  -> awaiting_confirmation
  -> understanding
  -> speaking
  -> listening

speaking --user speech activity--> interrupted -> transcribing
understanding --user speech activity--> interrupted -> transcribing

listening/transcribing/understanding/speaking
  -> paused | disconnected | failed | completed
```

The controller treats these as local presentation/orchestration states only. They do not replace server-authoritative task state or add public task statuses.

## VAD and duplex limitations

This increment consumes browser SpeechRecognition's native speech activity events where available. It does **not** introduce a second microphone capture pipeline or run a parallel Web Audio analyser against the same device. Browser-native event availability, echo cancellation, recognition service behavior and acoustic barge-in quality vary by browser and device.

Therefore:
- This is best-effort browser speech-activity integration, not a neural VAD implementation.
- Continuous recognition is requested, but browser APIs do not guarantee hardware-independent full-duplex capture while TTS is playing.
- Real microphone echo, headset/speaker routing, mobile backgrounding and interruption latency still require physical-device verification.
- A dedicated streaming STT/VAD provider or shared MediaStream transport would require an explicit architecture and contract decision; none is introduced here.

## Ownership and contract boundaries

- Chat 04-owned paths only: `frontend/src/chat04/`, `frontend/tests/e2e/chat04-voiceConversation.spec.ts` and this document.
- No Chat 01 renderer, Chat 02 UI, Chat 03 intelligence, Chat 06 identity or Chat 07 integration files were changed.
- Chat 03 submission and response generation are injected adapters; no parallel AI/task path exists.
- No new shared event, API field, schema, task status, identity or authorization behavior is published.
- The caller remains responsible for presenting the transcript and requiring explicit user confirmation before task submission.

## Verification status

Automated test coverage has been added for the controller's deterministic lifecycle and cancellation behavior. Exact-head GitHub Actions must pass before this increment can be marked CI-verified. Physical browser/device checks remain outstanding.

## Not claimed

- Neural or noise-robust VAD.
- Guaranteed acoustic echo cancellation or true full duplex on all devices.
- Streaming STT/TTS transport or chunked speech synthesis.
- Production-quality barge-in latency.
- Chat 03, Chat 01, Chat 02, Chat 06 or Chat 07 integration acceptance.
- Production or privacy acceptance beyond the existing approved speech and audio boundaries.
