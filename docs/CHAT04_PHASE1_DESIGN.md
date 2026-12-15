# Chat 04 — Phase 1 Voice Architecture and Contract Conformance

**Workstream:** Voice, Speech and Multilingual Engineering  
**Phase:** 1 — Voice architecture and implementation design  
**Status:** Design baseline for downstream implementation; not a claim of implementation or production acceptance.  
**Contract baseline:** Living Intelligence Landing API / capability / identity / model / frontend contracts v1.0.0, accepted by Chat 00.  
**Implementation branch:** `feat/landing-voice-multilingual`

## 1. Phase 1 objective

Define how voice becomes a progressive, user-controlled interaction mode for the Living Intelligence Landing while preserving text as the baseline. Chat 04 supplies speech input/output and turn control. It does not own landing task truth, model planning, policy decisions, identity, guest issuance, the 3D renderer, or landing UI presentation.

The first engineering increment is **push-to-talk voice input + response speech playback**, reusing existing browser and Character Studio speech paths. Full-duplex, neural VAD and chunked streaming are later increments, not assumed capabilities.

## 2. Frozen v1.0.0 conformance

Chat 04 pins the following existing contracts and will not redefine them:

- Landing request/response/error envelopes, conversation/task lifecycle and event replay: `docs/landing/API_CONTRACTS.md`.
- Capability discovery and server-side policy: `docs/landing/CAPABILITY_AND_POLICY_CONTRACTS.md`.
- Principal/guest actor resolution and audit redaction: `docs/landing/IDENTITY_AND_AUDIT_CONTRACTS.md`.
- Model request/response and authorized context: `docs/landing/MODEL_AND_RETRIEVAL_CONTRACTS.md`.
- Frontend transport/state projection and authenticated fetch-stream parser: `docs/landing/FRONTEND_STATE_MACHINE.md`.
- Normative schemas: `docs/landing/contracts/schemas/`.

A voice capture is a source of the user's message text. It is not a second task-admission API. Once speech is transcribed and confirmed/accepted by the user, the landing client submits the text through the same v1 conversation/task endpoint, with the same idempotency, actor, request-ID and authorization rules as keyboard input. Speech does not carry identity, owner, access tier, policy, approval or capability authority.

Task progress continues to use the frozen v1.0.0 task event catalogue and sequence/replay semantics. Chat 04 does not add new shared task event names or change task/event envelopes in this phase. The presentation states `listening` and `speaking` are ephemeral UI/avatar state and are not task statuses.

## 3. Existing system reuse

| Concern | Existing component | Phase 1 design |
|---|---|---|
| Browser STT | `frontend/src/components/Companion3D.tsx`, existing app voice handler | Encapsulate behind a typed Chat 04 voice adapter; feature-detect SpeechRecognition / webkitSpeechRecognition; keep text fallback. |
| Local TTS | `backend/app/character_studio/service.py:synthesize_speech` | Reuse this service as a local output adapter; do not create another audio asset store or provider client. |
| Browser TTS | Existing Companion SpeechSynthesisUtterance path | Retain as progressive fallback where local audio is unavailable. |
| Playback / interruption | Companion3D speech playback and `companion-interrupt` | Reuse through a narrow adapter; interruption must stop both browser utterance and active audio. |
| Visemes | Existing service cue generation and Companion3D audio-clock cue player | Chat 04 emits/consumes agreed cue data; Chat 01 owns rig, morph target and animation implementation. |
| Model response | `backend/app/llm.py` via Chat 03 integration | Chat 04 consumes the returned assistant text/response stream and does not make model calls itself. |
| HTTP transport | `frontend/src/api.ts` | Reuse central authenticated transport; no ad-hoc authorization fetch. |
| Actor and guest policy | `backend/app/security.py` / Chat 06 | Keep server-side actor resolution. No guest credential/session implementation in Chat 04. |

Current local synthesis produces complete WAV assets when Piper/eSpeak is available, and otherwise returns a browser fallback contract. The current tutor route is request/response. These paths are not full-duplex streaming and the viseme estimates are not guaranteed phoneme-accurate.

## 4. Component boundary

Chat 04's planned logical components:

1. **VoiceSessionController (frontend):** explicit user-initiated start/stop; one active capture session; session cancellation; browser API capability detection; permission and device error normalization.
2. **SpeechRecognitionAdapter (frontend):** provider-neutral recognition result containing transcript, locale, confidence when available, final/interim status and capture timestamps. Native API objects do not escape this adapter.
3. **TranscriptCommitGate (frontend):** keeps interim transcript separate; only final transcript may be submitted. The user can inspect/edit before submission. It routes through the existing landing composer/task admission path.
4. **SpeechOutputAdapter (frontend):** consumes assistant response text and selected locale; uses the existing backend WAV path when a valid audio URL is returned, then browser TTS as an explicit fallback. It supports `stop()`/interrupt.
5. **VoiceCapabilityService (backend):** reports configured speech capabilities without exposing executable paths, secrets, storage paths or provider credentials. Reuses Character Studio synthesis.
6. **AudioLifecyclePolicy (backend):** records only generated speech assets that are necessary for playback; ties access to the resolved actor; adds bounded retention/cleanup only after the retention policy is agreed with Chat 00 and privacy/security owners.
7. **SpeechLocaleResolver:** explicit user/character locale has priority; otherwise deterministic language selection is used. Automatic language identification and code-switching are separate later capabilities; never claim they exist until verified.

These are Chat 04 conceptual module responsibilities. Concrete filenames and cross-workstream ownership are finalized in the approved workstream file map before code changes.

## 5. Speech interaction lifecycle

### Input
1. User explicitly activates the microphone control (a click/tap/keyboard activation). No automatic microphone startup or background listening.
2. Browser asks for/uses microphone permission. Chat 04 never bypasses this permission.
3. Voice adapter starts one capture session and emits local ephemeral state `listening`.
4. Recognition returns interim/final transcript updates. Interim data is display-only.
5. Final transcript is shown to the user and can be edited/cancelled.
6. On user confirmation, text is submitted through the existing landing conversation/task API; all v1 validation, actor policy, idempotency and rate limits still apply.
7. Recognition end/error/permission denial always returns UI to a non-listening state and leaves keyboard input usable.

### Output
1. Chat 03's accepted assistant message/response stream is the source text. Chat 04 does not synthesize unaccepted planner output or internal reasoning.
2. Resolve requested locale from explicit conversation/character preference; do not infer privileged or sensitive user attributes.
3. Prefer configured local WAV synthesis when available; fallback is clearly identified browser TTS.
4. Playback may be interrupted by user action, new capture activation, route teardown or task cancellation.
5. On end/error/interrupt, clear active audio and viseme playback; emit only presentation-state transitions to the approved local bridge.
6. Speech output is optional: text response remains available and readable at every step.

## 6. State and event boundary

The Chat 02 / Chat 01 / Chat 03 integration contract must preserve two layers:

**Shared task state:** only v1.0.0 server-authoritative task and task-event state. Voice never invents task progress, completion or approval.

**Ephemeral presentation state:** `idle`, `listening`, `speaking`, plus the v1 companion states `planning`, `working`, `awaiting_approval`, `degraded`, `error`. These are render/UI signals, not server task state. Existing browser custom events may remain an internal transitional bridge but must not be treated as a public cross-workstream contract.

Proposed coordination (review required before a shared bridge is adopted):
- Chat 02 consumes microphone availability, listening, transcript-ready, speaking and voice-error presentation.
- Chat 03 provides accepted assistant text and, when available, a cancellable response stream; voice input is delivered as ordinary user text.
- Chat 01 consumes viseme cues/audio playback timing through its avatar-owned adapter; it retains ownership of 3D rendering and animation.
- Chat 06 supplies resolved principal/guest session and consent boundary. Guest restrictions are not implemented by the voice adapter.
- Chat 00 reviews any proposal that changes shared events/schemas.

No new shared event enum, API field or schema change is included in this Phase 1 document. A voice-specific extension requires a versioned change request and explicit Chat 00 approval.

## 7. Language strategy

Initial functional coverage target:
- English: `en-IN` baseline, with `en-US` / `en-GB` only where runtime voices support them.
- Hindi: `hi-IN`.
- Hinglish: treat as code-switched content, not an independently verified language model/voice. Preserve the original transcript and avoid destructive transliteration or forced conversion.

Locale rules:
- User-selected locale wins for the active interaction.
- Character locale is a default only when the user has not selected a locale.
- Recognition's returned language/locale is metadata, not proof of correct transcription.
- Unsupported locales degrade to text/manual selection without blocking conversation.
- Automatic language detection, dynamic per-utterance switching, pronunciation normalization and Hindi-English code-switch accuracy require dedicated evaluation before acceptance.

Existing Character Studio validation permits `en-IN`, `hi-IN`, `en-US`, `en-GB`. Existing phonemizer maps Hindi to eSpeak `hi` and other locales to `en-us`; this is not evidence of quality across Hinglish or all accents.

## 8. Privacy, security and retention design

- Microphone is activated only after explicit user gesture and browser permission.
- No ambient, always-on or hidden recording.
- Do not persist raw microphone audio by default. Browser recognition may be implemented by browser-vendor services; disclose browser/provider behavior in UX and do not claim all recognition is local.
- Do not log transcripts, raw audio, access tokens, provider credentials or complete model prompts as telemetry.
- If a future remote STT provider is selected, raw audio transmission requires explicit provider disclosure, consent, data-processing review, TLS and provider-specific retention controls. Provider selection is not fixed in this phase.
- Generated WAV assets are private actor-scoped application resources. Existing audio retrieval depends on current principal-protected Character Studio routes. Guest audio access remains unavailable until Chat 06 supplies and approves the guest session contract.
- Existing generated WAV and MFA alignment outputs persist in local storage; this phase does not invent a production retention period. Before automatic cleanup is implemented, Chat 00/privacy owners must approve duration, deletion semantics, orphan cleanup and backup propagation.
- Provider credentials remain server-only. Capability output must not reveal secrets or internal executable/model paths.
- Any authorization failure is fail-closed and must not reveal asset existence across actors.

## 9. Failure and degradation behavior

| Condition | Required behavior |
|---|---|
| SpeechRecognition unsupported | Disable voice input with a clear explanation; keyboard input remains available. |
| Microphone permission denied | Explain browser setting/retry path; do not repeatedly prompt automatically. |
| Device busy/no input device | Show a recoverable voice error; text mode remains active. |
| No speech / recognition timeout | Stop capture safely; keep draft text and allow retry or typing. |
| Recognition service/network failure | Preserve any visible transcript, disclose failure and fall back to text. |
| Unsupported locale | Offer supported locale/manual text mode; do not silently relabel transcript. |
| Local TTS unavailable | Return explicit browser fallback information; never fabricate an audio URL or audio asset. |
| Browser TTS unavailable | Show text response without speech. |
| Audio playback interrupted | Stop playback, clear viseme clock and return to idle/listening as appropriate. |
| Chat 03 response unavailable | Do not synthesize guessed content; preserve the server's degraded/error state. |
| Guest/session expires | Stop capture/playback and delegate re-authentication/guest renewal to Chat 06. |
| Task stream disconnect | Voice presentation may stop, but does not cancel or mutate the server task; client recovers via v1 snapshot/replay. |

## 10. Non-functional acceptance targets (to be measured, not claimed)

- Voice controls never block text chat or page startup.
- Capture starts only after a direct user action.
- Stop/interrupt clears active speech and active viseme cues within one animation frame after the event is handled.
- Final transcript is never submitted twice by duplicate recognition events; landing task admission still uses its required idempotency key.
- Provider and browser capability availability is reported truthfully.
- Measure recognition completion latency, TTS first-audio latency, interruption response, playback errors and provider fallback rates. Numeric SLO thresholds are set after a baseline run and target-device tests.
- Verify reduced-motion, keyboard/screen-reader announcement, transcript editing and responsive behavior with Chat 02.

## 11. Workstream integration and approval gates

| Workstream | Chat 04 deliverable | Other owner's approval/evidence |
|---|---|---|
| Chat 01 | Viseme/audio-clock cue interface and interrupt semantics | Confirm avatar adapter ownership, cue shape and lifecycle behavior. |
| Chat 02 | Voice availability/listening/transcript-ready/speaking/error states | Confirm UI states, microphone permission UX, transcript editing and accessibility. |
| Chat 03 | Accepted assistant text/stream and cancellation boundary | Confirm response chunk/finalization semantics; no model orchestration duplication. |
| Chat 06 | Principal/guest actor, consent and audio data access boundary | Confirm guest session and server-side permission behavior. |
| Chat 00 | v1.0.0 adoption and any voice-specific shared contract change | Explicit approval before shared contract/schema changes. |

Until those reviews exist, implementation may use existing internal browser/Companion hooks only and must not publish a new shared interface.

## 12. Planned implementation sequence

1. Contract pin and conformance fixtures: reference normative v1.0.0 schemas; test that speech-to-task flow carries only accepted user text and uses the same task-admission path.
2. Voice adapter extraction: isolate browser STT/TTS behind typed adapters without changing UI ownership or existing task payloads.
3. Safe push-to-talk: explicit permission/start/stop, interim/final transcript separation, edit/confirm gate, cancellation and text fallback.
4. Local TTS reuse: wrap existing Character Studio `synthesize_speech`; truthful browser fallback; actor-scoped WAV retrieval.
5. Interruption and avatar handoff: preserve existing interruption behavior and coordinate viseme/audio-clock cues with Chat 01.
6. Locale support: deterministic `en-IN` / `hi-IN` selection; test mixed Hindi-English text without promising automatic language detection.
7. Privacy lifecycle: add approved retention/deletion policy only after Chat 00/privacy owner decision; cover asset ownership and cleanup tests.
8. Integration/regression: unit/API/E2E tests, full backend CI, frontend build, Playwright, then real browser/device matrix.

## 13. Phase 1 exit criteria

- [x] Existing speech components and reuse boundaries inventoried in Phase 0 audit.
- [x] Frozen v1.0.0 shared contract baseline reviewed and pinned.
- [x] Voice input/output, interruption, locale, privacy and degraded-mode design documented.
- [ ] Chat 01/02/03/06 integration boundaries acknowledged by their owners.
- [ ] Chat 00 confirms this workstream design and any shared-contract extension requirement.
- [ ] File ownership map and implementation scope approved before first runtime code change.
- [ ] Design review and Phase 1 acceptance recorded by Chat 00.

**Current status: Phase 1 design drafted; Phase 1 acceptance pending integration-owner and Chat 00 review. No runtime code has been changed by this design artifact.**
