# Workstream 4 — Companion, Voice & Creator Studio

**Repository implementation:** extended and regression-tested.  
**Release-environment acceptance:** pending the target-machine and provider checks listed below.  
**Branch:** `import/companion-os-source`.

This workstream contains five product concepts. The platform is local-first and personal; optional runtimes and provider credentials remain explicit dependencies.

## 1. Companion Interface

Implemented surfaces:
- Persistent kernel conversations through `/api/v1/kernel/chat` with conversation IDs retained by the React client.
- Companion response, emotion/gesture events, voice input/output controls and interrupt events.
- Character-aware tutoring through `POST /api/v1/character-studio/tutor/respond`.
- Companion UI is integrated into the main application rather than being a separate demo page.

Acceptance boundary:
- Verify keyboard-only operation, mobile/responsive layouts, screen-reader announcements, microphone permission denial and expired-session recovery in a real browser.
- The browser recognition API is not uniformly available; text interaction remains the fallback.

## 2. Voice Engine

Implemented:
- Browser SpeechSynthesis fallback and SpeechRecognition push-to-talk.
- Optional local Piper and eSpeak/eSpeak NG synthesis with language, speed and pitch configuration.
- Audio asset persistence and authenticated audio retrieval.
- Estimated grapheme/phonemizer viseme cues; optional Montreal Forced Aligner (MFA) forced alignment for PCM WAV plus exact transcript.
- Speech interruption cancels browser speech or pauses active audio, clears cue state and returns the companion to listening/idle.
- Explicitly selected but unavailable local TTS engines now return a clear warning instead of silently appearing to have succeeded.

Regression coverage:
- Missing explicitly selected Piper/eSpeak binaries produce browser fallback plus an explanatory warning.
- Audio fallback still returns a bounded non-zero duration and cue metadata.

Limitations:
- Browser SpeechRecognition and SpeechSynthesis depend on browser/device support.
- Estimated visemes are not phoneme-accurate. Only configured MFA alignment is phone-interval-derived, and its quality depends on installed model/dictionary language coverage.
- Full-duplex streaming, neural VAD and low-latency streaming TTS are not claimed.

## 3. 3D Avatar System

Implemented:
- Three.js viewer with procedural fallback avatar and GLB/glTF loading.
- AnimationMixer integration, idle/wave/present/point/think action lookup, blink animation, morph-target expression and viseme control.
- Character profile editor, profile version history/restore, reference image upload validation, portrait generation and expression/pose sheets.
- Blender starter rig generator and GLB export route.
- Dialogue script parsing, editable timeline/version history, queued render jobs, MP4/audio/subtitle artifacts and retry endpoint.
- Blender 3D rendering is the default; portrait rendering is an explicit fallback.

Required external verification:
- Install Blender 4.x and FFmpeg; inspect generated GLB topology, rig weights, facial shape keys and animation clips in the actual browser viewer.
- Run end-to-end TTS, interruption, MFA alignment and MP4 render on the target OS.
- Confirm queued render retry and partial artifact cleanup under process interruption.

## 4. Creator Studio

Implemented:
- Persistent editable drafts, autosave/revision history and guarded draft → review → ready → published/archive transitions.
- Required editorial review notes before Ready.
- Explicit user confirmation for LinkedIn, YouTube and Instagram publication; manual publication evidence can also be recorded.
- OAuth connection status, reconnect and local credential removal for supported providers.
- Platform publishing remains credential-gated and review-first.

Required external verification:
- Use provider test/private accounts and verify token expiry, permission denial, upload errors, duplicate prevention and partial-failure reconciliation for each configured provider.
- Local credential removal does not revoke a remote OAuth grant; revoke that grant in provider account settings.

## 5. Daily AI Reels / Career Intelligence Feed

Implemented:
- Finite daily feed and technology intelligence sourced from a bounded allowlist of official RSS/Atom feeds.
- Bounded XML response parsing, host allowlisting, canonical URL normalization, tracking parameter removal, cross-source deduplication, publication dates, recency labels and source attribution.
- Added deterministic multi-label topic classification (programming, AI/ML, cybersecurity, cloud/DevOps, web platform and career/industry) to make feed items filterable/rankable by user-facing domains.
- Fixed whitespace normalization in RSS/Atom text extraction.
- Feed entries retain an explicit `source-not-independently-verified` status; topic classification is keyword-based and is not fact-checking.

Limitations:
- This is a technology/career intelligence feed, not a verified news service or fully generated AI video-reels pipeline.
- Feed quality, ranking relevance, stale-source behavior and accessibility still require longitudinal and browser evaluation.

## Regression tests added

`backend/tests/test_workstream4_companion_feed.py` covers:
- Real whitespace normalization in feed XML.
- Multi-label feed topic classification.
- Canonical URL, freshness, topic and provenance metadata.
- Explicit Piper/eSpeak unavailability and honest browser fallback reporting.

Run:
```bash
cd backend
PYTHONPATH=. python -m pytest -q tests/test_workstream4_companion_feed.py
```

## Completion decision

The repository already contained the principal interfaces and end-to-end local workflows for all five concepts. This pass repaired a feed parser defect, added explicit TTS fallback diagnostics, and added focused regression tests and documentation.

**Do not mark release acceptance complete solely from unit tests.** Browser QA, real Blender/FFmpeg/MFA execution, microphone/device compatibility, and real OAuth/provider publishing remain external acceptance gates. No deployment or live external publication was performed.


## Stage 4 audit and regression hardening

The follow-up reliability/security pass adds the following repository-level safeguards:

- Instagram publication accepts only public HTTPS media URLs; embedded credentials, localhost/local/internal hosts, and private or reserved IP literals are rejected before a provider request. Malformed URLs return HTTP 422 rather than an unhandled server error.
- YouTube uploads validate title length, description length and the supported `private` / `unlisted` / `public` privacy values before invoking the provider adapter.
- GLB export responses no longer disclose the server's absolute Blender artifact path. The API returns a boolean indicating whether the optional blend artifact exists.
- Technology feed retrieval streams response chunks and enforces the 2 MB cap while reading, rather than downloading an unbounded response and checking its size afterward. DTD and custom entity declarations are rejected before XML parsing.
- Backend regression tests cover character profile version restoration, principal isolation for character and audio assets, honest browser voice fallback, Creator Studio upload validation, and bounded/DTD-safe feed parsing.
- Playwright acceptance covers character creation, voice fallback and tutor response, plus the Creator Studio draft → review → ready journey.

These checks improve repository-level assurance; they do not replace the target-machine Blender/FFmpeg/MFA/microphone matrix or live OAuth and provider-account verification described above.
