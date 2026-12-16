# Chat 04 — Remaining Roadmap Implementation (Phases 6–14)

**Workstream:** Voice, Speech and Multilingual Engineering  
**Implementation branch:** `feat/chat04-voice-integration-reliability`  
**Base:** `feat/chat04-neural-vad-streaming-duplex`  
**Scope:** Chat 04-owned implementation only. This record does not grant cross-workstream contract approval or mark acceptance gates complete.

## Executive status

The supplied HAT 04 roadmap numbers Phases 6–14 differently from the earlier Chat 04 runtime increments. In this document, phase numbers follow the supplied HAT 04 roadmap exactly:

| HAT phase | Scope | Implementation status |
|---|---|---|
| 6 | Voice and 3D Companion integration | Adapter data exists; Chat 01 integration/contract acknowledgement remains blocked |
| 7 | Landing-page voice interface integration | Chat 04 controller is reusable; Chat 02 UI integration remains blocked |
| 8 | Guest/authenticated voice sessions | Existing central authenticated transport is reused; Chat 06 server-side guest policy integration remains blocked |
| 9 | Personalisation and accessibility | Requirements documented; UI-owned controls and end-to-end accessibility validation remain with Chat 02 |
| 10 | Audio performance and reliability | Bounded numeric metrics collector wired to controller/audio lifecycle and tested; telemetry export and device baselines remain |
| 11 | Voice security and privacy | Existing fail-closed and local-audio lifecycle controls retained; deployment/privacy policy and cross-tenant acceptance remain |
| 12 | Testing and QA | Automated adapter/controller/metrics tests exist; cross-workstream and physical-device matrix remains |
| 13 | Acceptance criteria | Evidence matrix prepared; acceptance/approval deliberately deferred |
| 14 | Documentation and handover | This implementation record and supporting module documentation added |

## Phase 6 — Voice and 3D Companion integration

Existing Chat 04 speech output metadata includes audio duration, alignment mode, viseme cues, language, engine, fallback state and cumulative chunk offsets. The voice controller forwards speech metadata and fallback callbacks to its host. Chunked TTS shifts viseme cue timestamps into the cumulative utterance timeline.

**Delivered in earlier Chat 04 increments**
- Audio-clock-compatible viseme cue metadata is preserved.
- Chunked TTS exposes segment index and cumulative segment start offset.
- Interrupt/stop cancels playback and clears Chat 04's active speech session.
- Missing alignment data does not prevent speech playback.

**Not changed here**
- Chat 01 renderer, rig, facial animation, cue consumer or its owned event handling.
- No new public event or shared schema was published.

**Remaining dependency:** Chat 01 must confirm the consuming interface, cue provenance mapping and interruption/cleanup semantics. The prior review of PR #37 identified provenance mapping, interrupt state, URL trust and playback-failure degradation items. Those are not silently changed by Chat 04.

## Phase 7 — Landing-page voice interface integration

The existing framework-independent `VoiceConversationController` exposes lifecycle, transcript, transcript-ready, assistant-text, interruption, speech metadata, fallback and error callbacks. It also requires explicit transcript confirmation before forwarding user text to the injected conversation adapter.

This keeps the speech engine reusable by the landing UI without adding a second composer, task API or UI implementation.

**Remaining dependency:** Chat 02 owns microphone controls, waveform, captions, transcript review, accessible announcements, mute/stop controls and responsive presentation. No Chat 02 files are modified in this phase.

## Phase 8 — Guest and authenticated voice sessions

The speech output adapter reuses the central authenticated application transport and the existing principal-protected Character Studio audio retrieval route. It rejects external/unexpected audio paths and treats 401/403 as hard authorization failures rather than falling back in a way that could mask access denial.

Chat 04 does not accept client-supplied owner, role, subscription, guest tier or quota values as authority.

**Remaining dependency:** Chat 06 must supply the approved guest actor/session and usage-enforcement integration. Guest quotas, session expiry, audit events and cross-tenant isolation must be enforced server-side by the identity/authorization owner. Chat 04 does not create a parallel guest credential or quota system.

## Phase 9 — Personalisation and accessibility

The voice controller preserves a text-first path: speech output is optional, transcript submission is explicitly confirmed, and output failure returns control to the conversation controller. Locale is explicit and deterministic; unsupported locale values do not silently relabel content.

**Remaining dependency:** Voice selection controls, speed controls, captions, keyboard operation, screen-reader announcements, reduced-motion behavior and visual error states are UI responsibilities owned by Chat 02. The current Character Studio API does not establish a general selectable neural voice catalogue or adjustable synthesis speed, so Chat 04 does not expose settings that the provider cannot honor.

## Phase 10 — Audio performance and reliability

Added `frontend/src/chat04/voiceMetrics.ts` and connected it to `VoiceConversationController` and the local audio playback adapter.

The collector:
- Records numeric-only latency and reliability measurements.
- Supports time to first transcription, end-of-speech detection delay, time to first audio, buffering delay and interruption latency.
- Supports recognition failure, speech output failure and session disconnect counters.
- Computes count, min, max, mean, p50 and p95.
- Bounds retained samples per metric (default 100; hard maximum 1,000).
- Rejects negative and non-finite samples.
- Retains no transcript, raw audio, user identifier, session token or provider credential.
- Exposes aggregate snapshots through `controller.metricsSnapshot` and optional `onMetricsSnapshot` callback.
- Records time to first transcription, end-of-speech debounce/detection delay, time to first audio playback, local audio buffering delay, interruption stop latency, recognition/output failures and explicit disconnects.
- Keeps data in memory; it does not create a new analytics endpoint or telemetry destination.

Added `frontend/tests/e2e/chat04-voiceMetrics.spec.ts` covering bounded samples, percentile calculation, invalid values, counters, timer stability and clearing.

**Remaining work:** Export only through an already-approved host telemetry path, if authorized, and measure actual device/network baselines. The controller does not export metrics or persist them beyond its in-memory collector.

## Phase 11 — Voice security and privacy

Existing implementation controls retained:
- Explicit foreground microphone activation; no automatic page-load listening.
- Silero VAD raw segments remain in memory and are discarded by the Chat 04 adapter.
- Stop/pause/disconnect/dispose release the VAD microphone.
- Browser SpeechRecognition is disclosed as potentially vendor-processed; it is not claimed to be local/offline.
- Generated audio uses the existing authenticated Character Studio route.
- External audio URLs are rejected.
- 401/403 failures fail closed.
- Cancellation aborts pending work and releases temporary object URLs.
- Metrics collector accepts numeric measurements only.

**Remaining work:** Production CSP/self-hosting for VAD model/WASM assets, explicit product retention policy, provider data-processing review, guest authorization and cross-tenant security tests require deployment/privacy/Chat 06 decisions. No retention duration is invented here.

## Phase 12 — Testing and quality assurance

Existing automated tests cover STT adapter behavior, locale handling, speech output, chunked playback/cancellation, conversation lifecycle, neural VAD injection/barge-in and backend audio authorization regressions. This increment adds deterministic performance collector tests, controller lifecycle instrumentation tests and a speech-output buffering callback test.

The repository CI is the verification mechanism for the branch. These tests do not replace:
- Chat 01 avatar/lip-sync integration tests.
- Chat 02 landing-page accessibility and UI tests.
- Chat 03 end-to-end intelligence/response-stream tests.
- Chat 06 guest/quota/session-expiry tests.
- Chat 07 integrated browser/device QA.
- Physical microphone, speaker/headset, Bluetooth and mobile background tests.

## Phase 13 — Acceptance evidence

Acceptance is intentionally not performed during the implementation-only stage. The evidence checklist is:

| Requirement group | Evidence required | Status |
|---|---|---|
| STT/TTS/VAD/controller | Chat 04 automated tests and CI | Implemented; exact-head CI pending |
| Chunked speech and cancellation | Playwright tests | Implemented; prior Phase 6 CI passed |
| Avatar timing/lip-sync | Chat 01 consumer confirmation + integrated test | Pending |
| Landing voice UI/accessibility | Chat 02 integration + accessibility test | Pending |
| Guest/auth policy | Chat 06 server-side test evidence | Pending |
| Performance | Runtime instrumentation implemented; device/network measurements pending | Partial |
| Privacy/security | Deployment CSP, retention, provider and tenant review | Partial |
| Cross-workstream E2E | Chat 07 integrated test report | Pending |
| Final acceptance | Chat 00 decision | Deferred |

No criterion is marked accepted solely because a module or test was added.

## Phase 14 — Documentation and handover

This document records implementation boundaries, remaining dependencies and evidence requirements. The existing detailed records remain authoritative for earlier phases:
- `docs/CHAT04_PHASE0_AUDIT.md`
- `docs/CHAT04_PHASE1_DESIGN.md`
- `docs/CHAT04_PHASE2_IMPLEMENTATION.md`
- `docs/CHAT04_PHASE3_IMPLEMENTATION.md`
- `docs/CHAT04_PHASE4_IMPLEMENTATION.md`
- `docs/CHAT04_PHASE5_IMPLEMENTATION.md`
- `docs/CHAT04_PHASE6_ADVANCED_AUDIO.md`

## Implementation-only conclusion

Chat 04 has implemented the speech adapters, conversation orchestration, neural VAD, incremental chunked WAV playback, cancellation behavior and bounded in-memory performance metrics. The remaining roadmap items that require Chat 01/02/03/06/07 interfaces, server-owned guest policy, production deployment choices or physical devices are recorded as dependencies rather than simulated or claimed complete.

No shared contracts were changed, no other workstream files were modified, and no PR was merged or marked ready for approval.


## Cross-workstream integration addendum — Chat 01 renderer and authenticated Landing

The integration candidate in `docs/landing/CHAT01_CHAT04_SPEECH_BRIDGE_INTEGRATION.md` closes the earlier Chat 01 renderer contract dependency at the implementation level. Chat 04 remains the sole playback owner; the renderer observes the exact active audio element and its clock. Chunk offsets, visemes, browser-boundary fallback, interruption, errors and cleanup now cross a versioned event envelope.

The reusable `VoiceConversationController` is mounted in authenticated Character Studio with the selected character ID. Confirmed transcripts use the existing authenticated Landing conversation/task admission API with an idempotency key and `suggest_only`; the backend remains the authorization and task owner. Guest voice access is not introduced.

The new browser integration suite composes the actual controller, task adapter, chunked output and renderer, and covers cumulative offsets, single playback, barge-in and unmount cleanup. These changes supersede the earlier Phase 6/7 integration-dependency notes for this candidate only. Exact-head CI, Chat 07 independent verification and human/device microphone sign-off remain pending until separately evidenced.
