# Chat 04 — Phase 0 Repository Audit

**Workstream:** Voice, Speech and Multilingual Engineering  
**Repository:** `DHRITII-AS11/companion-os`  
**Audit status:** Repository-side static audit documented; formal Phase 0 acceptance remains with Chat 00.  
**Branch:** `feat/landing-voice-multilingual`  
**Scope:** Audit and evidence only. No runtime implementation or changes to other workstream-owned files are included in this commit.

## 1. Repository and branch evidence

- Default branch: `main`.
- Approved feature branch: `feat/landing-voice-multilingual`.
- Branch was created from `main` after Chat 00 approved the branch name and workstream scope.
- Branch URL: https://github.com/DHRITII-AS11/companion-os/tree/feat/landing-voice-multilingual

## 2. Existing implementation inventory

| Concern | Existing implementation | Audit finding |
|---|---|---|
| Browser STT | `frontend/src/components/Companion3D.tsx` and existing application voice controls | Browser SpeechRecognition / webkitSpeechRecognition is used for push-to-talk paths. Browser and device support is variable. |
| Browser TTS | `frontend/src/components/Companion3D.tsx` | SpeechSynthesisUtterance is the fallback. It is not a provider-neutral low-latency streaming transport. |
| Local TTS | `backend/app/character_studio/service.py` | Optional Piper and eSpeak/eSpeak NG adapters; availability depends on installed executable and voice model. |
| Audio API | `backend/app/character_studio/routes.py` | Existing speak and audio retrieval routes are part of Character Studio; preserve and extend rather than duplicate. |
| Viseme generation | `backend/app/character_studio/service.py` | Phonemizer-derived or grapheme-estimated cues exist. Estimates are not equivalent to forced alignment. |
| Audio-clock avatar playback | `frontend/src/components/Companion3D.tsx` | Existing audio playback consumes viseme cues and emits speech cue events. |
| Forced alignment | Character Studio service; optional MFA runtime | MFA is optional and requires external model/dictionary configuration. |
| Voice UI / character settings | `frontend/src/components/CharacterStudio.tsx` and Companion surfaces | Existing UI and voice settings should be reused; Chat 02 owns landing presentation. |
| Conversation response | Existing tutor endpoint and Chat 03 intelligence workstream | Current tutor workflow is request/response, not continuous full-duplex speech. |

Existing API surface documented in `docs/CR26_CHARACTER_STUDIO_IMPLEMENTATION.md` includes:
- `GET /api/v1/character-studio/capabilities`
- `POST /api/v1/character-studio/avatar/speak`
- `GET /api/v1/character-studio/audio/{uuid}.wav`
- `POST /api/v1/character-studio/tutor/respond`
- `POST /api/v1/character-studio/avatar/align`
- `GET /api/v1/character-studio/alignment/{uuid}.TextGrid`

## 3. Reuse and duplication assessment

Chat 04 will extend the existing Character Studio voice service and Companion speech event path. It will not create a second TTS service, second audio asset store, second avatar speech player, or second viseme implementation.

Ownership boundaries:
- Chat 04: speech engines, STT/TTS orchestration, VAD, streaming speech transport, multilingual processing, speech turn-taking, audio lifecycle/privacy, voice tests/docs.
- Chat 01: avatar/3D implementation and visual rig/animation assets. Chat 04 supplies agreed speech/viseme data; it does not take over avatar rendering.
- Chat 02: landing UI and user-facing microphone/voice state presentation. Chat 04 supplies agreed voice states/events.
- Chat 03: intelligence orchestration, context and response generation. Chat 04 consumes agreed response-stream interfaces and does not duplicate the LLM/orchestration layer.
- Chat 06: identity, guest/authenticated session policy and permission enforcement. Chat 04 integrates with those controls and does not create a parallel auth policy.
- Chat 00: shared contract and cross-workstream governance approval.

No implementation changes to protected files owned by Chats 01, 02, 03 or 06 are part of this audit.

## 4. Dependency assessment

### Browser/platform APIs
- Web Speech API: SpeechRecognition / webkitSpeechRecognition and SpeechSynthesis.
- Browser microphone access and permission UX are controlled by browser/platform policy.
- Support, language packs, event behavior and audio routing vary by browser, OS and device.

### Optional local dependencies and providers
- Piper TTS CLI/runtime and compatible ONNX voice model.
- eSpeak / eSpeak NG executable and voice data.
- `phonemizer` for phoneme-informed estimated viseme cues.
- Montreal Forced Aligner CLI, acoustic model and pronunciation dictionary for optional forced alignment.
- FFmpeg and Blender are used by adjacent media workflows, not prerequisites for the basic browser voice path.
- No external hosted STT/TTS provider is mandated by the current implementation inventory. Provider selection remains a design decision for a later phase.

Reference: `backend/requirements-character-studio.txt` and `docs/CR26_CHARACTER_STUDIO_IMPLEMENTATION.md`.

## 5. Architecture boundary and known capability gaps

The existing implementation is not evidence of the following capabilities:
- Full-duplex / continuously streamed STT-to-response-to-TTS.
- Neural or production VAD.
- Low-latency chunked/streaming TTS.
- Robust automatic language identification and in-session language switching.
- Verified Hindi/Hinglish quality across target browsers and local voice models.
- Production-grade phone-level viseme timing without configured alignment assets.
- Measured latency, interruption recovery and device compatibility baselines.

These are future design/implementation/acceptance concerns, not claims of current capability.

## 6. Security, privacy and lifecycle assessment

Evidence already present:
- Character Studio routes are described as using the application's local API-token boundary.
- Backend regression tests include principal-scoped access checks for character profiles and private audio assets.
- Existing tests check that browser fallback is reported honestly and does not fabricate an audio asset.
- The audio storage root is configurable through `COMPANION_STORAGE_DIR`; the Character Studio service maintains an audio asset directory under its storage root.

Gaps requiring explicit design and verification before production acceptance:
- Document microphone consent and permission-denial/recovery UX end-to-end.
- Verify whether any raw microphone audio is transmitted, where it is transmitted, and whether it is persisted.
- Establish retention, expiry, deletion and orphan cleanup rules for generated audio and alignment artifacts.
- Verify guest restrictions with Chat 06's server-side session/permission contract.
- Verify authenticated audio retrieval, ownership checks and error behavior in deployed/runtime conditions.
- Ensure provider credentials remain server-side and are never exposed to browser bundles or client logs.

No claim is made that a complete retention/expiry policy or guest-policy integration is already proven.

## 7. Test inventory and verification limits

Existing evidence:
- `backend/tests/test_workstream4_companion_voice_creator.py` includes Character Studio regression coverage, principal-scoped character/audio retrieval, and a browser-speech fallback contract test.
- `frontend/tests/e2e/workstream-4-companion-creator.spec.ts` exercises Character Studio creation, browser voice fallback and tutor response through mocked API responses.
- `docs/WORKSTREAM4_COMPLETION.md` records the known limitations and target-machine checks.

Not proven by those tests:
- Real microphone capture or browser permission prompts.
- Actual browser/device speech recognition and synthesis.
- Full-duplex behavior, VAD accuracy, interruption latency or streaming TTS.
- Hindi/Hinglish speech quality or automatic language switching.
- Real provider/network failure recovery.
- Physical Windows, Android or iOS acceptance.

This document records static repository evidence. It does not claim that the test suite was executed during this audit commit.

## 8. Shared contract compliance — pending source-of-truth verification

Chat 00 requires alignment with the Phase 2 shared contract baseline `v1.0.0`, with speech-specific extensions proposed separately.

The repository searches and documentation reviewed for this audit did not identify an authoritative Phase 2 `v1.0.0` contract artifact or canonical schema location. Therefore:
- Chat 04 acknowledges the required baseline and will not unilaterally redefine shared event/API contracts.
- No shared event/API contract changes are proposed or implemented in this Phase 0 audit.
- Before Phase 1 contract design, Chat 00 should point Chat 04 to the authoritative baseline artifact/path (or confirm its canonical location).
- Any proposed speech-event extensions will be documented separately and submitted to Chat 00 and affected workstreams for review before implementation.

## 9. Phase 0 acceptance matrix

| Chat 00 requirement | Evidence / result | Status |
|---|---|---|
| Repository audit | Existing frontend, backend, API, tests and docs inventoried above | Documented |
| Reuse assessment | Existing Character Studio service, browser speech, audio playback and viseme path identified | Documented |
| Dependency assessment | Browser APIs, optional local runtimes and external model assets listed | Documented |
| Ownership compliance | Explicit workstream boundaries and no protected-file implementation changes | Documented |
| Architecture boundaries | STT, TTS, VAD, streaming, orchestration and multilingual gaps separated | Documented |
| Security and privacy | Existing controls and unresolved retention/consent/guest checks recorded | Documented with gaps |
| Testing assessment | Existing tests and unavailable hardware/device acceptance distinguished | Documented |
| Contract compliance | Baseline acknowledged; authoritative v1.0.0 artifact not located; no contract changes made | Pending Chat 00 source-of-truth pointer |

## 10. Formal status and next gate

**Chat 04 repository-side Phase 0 audit evidence is documented in this file.** Formal Phase 0 acceptance remains a Chat 00 governance decision after reviewing this artifact and confirming the canonical Phase 2 contract baseline.

No Phase 1 implementation is included in this commit. The branch contains only this Phase 0 audit document.
