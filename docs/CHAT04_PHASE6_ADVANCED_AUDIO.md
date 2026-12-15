# Chat 04 — Phase 6 Advanced Real-Time Audio

**Workstream:** Voice, Speech and Multilingual Engineering  
**Branch:** `feat/chat04-neural-vad-streaming-duplex`  
**Baseline:** Chat 04 runtime head `4b06e8282a889cc51aa3b706748ea1934b28b361`  
**Status:** Advanced audio implementation increment committed; exact-head GitHub Actions passed; physical-device acceptance pending.

## 1. Silero neural VAD

Added `frontend/src/chat04/sileroVad.ts`.

- Uses Silero VAD v6 through the pinned `@ricky0123/vad-web@0.0.31` browser bundle and ONNX Runtime Web `1.22.0`.
- Model inference runs locally in the browser using WebAssembly/Web Audio AudioWorklet.
- Runtime and model assets load lazily after an explicit voice-session start; no page-load microphone activation.
- Requests mono microphone capture with browser echo cancellation, noise suppression and automatic gain control enabled.
- Uses separate positive/negative thresholds, a short speech-end redemption window, pre-speech padding and minimum speech duration.
- Emits speech-start and speech-end activity to the Chat 04 controller. Speech start interrupts active TTS or aborts an in-flight response.
- Raw VAD audio segments are processed in memory and discarded; this adapter does not upload or persist them.
- Stop/pause lifecycle releases the VAD microphone stream. Initialization failure is surfaced through `onVoiceActivityError` and degrades to native browser recognition activity events.

The Silero runtime, model and ONNX WASM files are currently fetched from pinned jsDelivr CDN URLs. They are not vendored/self-hosted in this change. Deployments with restrictive CSP or no CDN access must self-host these assets before enabling neural VAD.

## 2. Simultaneous capture and playback (full-duplex-capable path)

Updated `frontend/src/chat04/voiceConversation.ts`.

- Silero microphone capture remains active while assistant audio is playing.
- Existing continuous browser SpeechRecognition is kept active during response generation and playback.
- Silero speech-start is an independent barge-in signal; it stops active output and aborts a pending response turn.
- Transcript confirmation pauses the neural capture path to avoid ambient speech being collected while the user reviews the transcript. Capture restarts on confirmation/cancellation.
- Pause, disconnect, stop and disposal release the VAD stream and invalidate late asynchronous initialization.

This provides a concurrent capture + playback architecture on supported browser/device combinations. It does **not** guarantee acoustic full duplex on every device: OS audio routing, microphone hardware, browser speech-recognition service behavior, echo cancellation, speaker leakage, Bluetooth profiles and mobile background policies remain platform-dependent. Browser Web Speech recognition may also process audio through the browser vendor's service. No hardware-independent guarantee is claimed.

## 3. Incremental chunked TTS

Updated `frontend/src/chat04/speechOutput.ts`.

- Long responses are segmented at sentence/phrase boundaries, then whitespace, with a maximum target of 240 characters per segment.
- Each segment reuses the existing authenticated Character Studio speech endpoint and actor-protected WAV retrieval route.
- The first segment begins playback as soon as its synthesis and download complete; subsequent segments are synthesized and played sequentially.
- Viseme cue timestamps are offset into the cumulative utterance timeline and callbacks include internal segment index/start-offset metadata.
- If local synthesis/playback fails, browser speech continues from the first unspoken segment rather than replaying the completed portion.
- Stop aborts in-flight synthesis/download, stops current playback, releases object URLs and prevents subsequent segments from starting.
- Authorization failures remain fail-closed; they are never hidden by browser fallback.

This is **incremental chunked synthesis and playback** over the existing request/response WAV API. It is not a persistent WebSocket/PCM stream or token-synchronous neural TTS transport. The existing backend engine still completes each WAV segment before that segment can play.

## 4. Ownership and contracts

- Changes are confined to Chat 04-owned `frontend/src/chat04/`, Chat 04 Playwright tests and Chat 04 documentation.
- No Chat 01 renderer, Chat 02 UI, Chat 03 intelligence, Chat 06 identity or Chat 07 integration files are changed.
- No new public event, shared schema, task status, identity rule or task-admission API is introduced.
- Chat 03 response submission remains injected through the existing adapter; Chat 01 continues to own avatar rendering and viseme consumption.

## 5. Verification

Added/updated Playwright coverage for:
- Neural VAD lifecycle injection, independent barge-in and microphone cleanup.
- Bounded TTS chunk splitting, sequential synthesis/playback, cumulative metadata offsets and cancellation.
- Existing transcript confirmation, response cancellation, permission handling and speech-output fallback regressions.

Exact-head GitHub Actions run `49566916862` on commit `3ac3acac21410867daa53bab9c0e9212bac08f3f` passed both backend and frontend jobs. Target-device tests remain pending.

## 6. Acceptance still required

- Verify Silero model/WASM loading under the production Content Security Policy and deployment network policy.
- Test Chrome/Edge/Safari and Android/iOS device microphone concurrency while local WAV/browser TTS is playing.
- Measure echo leakage, false barge-in, missed speech, first-audio latency, inter-segment gaps and interruption latency.
- Verify real Piper/eSpeak configured-model output and browser fallback across `en-IN` and `hi-IN`.
- Decide whether true PCM/WebSocket streaming TTS is required beyond the implemented incremental WAV-chunk path.

**Completion statement:** Neural VAD and incremental chunked TTS are implemented in Chat 04. A concurrent microphone-capture/TTS-playback path is implemented for supported runtimes. Universal guaranteed full-duplex acoustics and true network-streamed PCM TTS are not claims of this increment and require platform/provider capabilities plus physical acceptance.
