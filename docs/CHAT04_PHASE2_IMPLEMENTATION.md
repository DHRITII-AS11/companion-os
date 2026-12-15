# Chat 04 — Phase 2 Runtime Implementation Record

**Workstream:** Voice, Speech and Multilingual Engineering  
**Authorization:** Chat 00 Phase 1 architecture approval and runtime authorization, recorded in issue #45 comment 7726144100.  
**Accepted design baseline:** `049e3031214524e47d451bfad0a34a00c57534a9`  
**Runtime work branch:** `feat/chat04-phase2-voice-runtime`  
**Status:** Isolated implementation increment committed; integration and runtime acceptance remain pending.

## Scope implemented

- Added `frontend/src/chat04/speechRecognition.ts`, a Chat 04-owned, framework-independent browser SpeechRecognition adapter.
- Added `frontend/tests/e2e/chat04-speechRecognition.spec.ts` using the repository's existing Playwright runner for support detection, interim/final transcript separation, cumulative native result handling, permission error normalization, session termination, unsupported-runtime handling and locale precedence.
- Added backend regression coverage in `backend/tests/test_workstream4_companion_voice_creator.py` for speech request bounds and generated audio registration/download using the existing Character Studio service/routes.
- Added `frontend/src/chat04/speechLocale.ts` for deterministic locale selection: explicit user locale, then character default, then `en-IN`; unsupported explicit user locale returns `null` rather than being silently relabeled.
- Fixed cumulative Web Speech API result processing by honoring `resultIndex`, preventing previously finalized phrases from being appended repeatedly.
- Reused existing speech service, API routes and asset store. No new API endpoint, task status, event schema, model client, authentication transport or audio store was introduced.

## Validation and implementation corrections

- The initial adapter test was placed under `frontend/src` and imported Vitest, which is not installed in this repository and caused the production TypeScript build to fail. It was moved into `frontend/tests/e2e/` and converted to the existing Playwright test runner.
- The test fake now returns the same recognition instance to which the adapter attaches callbacks, so emitted events exercise the actual adapter handlers.
- Duplicate backend voice regression test definitions were removed.
- Added regression coverage for cumulative native recognition result lists and deterministic locale selection.
- CI run `49486700069` is the first run against the current implementation head; its final result is pending.

## Ownership correction

An initial experimental edit to the broad workspace entrypoint `frontend/src/App.tsx` and a companion stylesheet was made before the Chat 02 ownership boundary was fully accounted for. Those changes were subsequently reverted to the accepted design baseline, and the stylesheet was deleted. The current branch retains Chat 04-owned adapter/test files only, plus the existing Chat 04 backend regression-test file.

## Explicitly not claimed

- This does not yet wire the adapter into the Landing or workspace UI; Chat 02 integration is deferred.
- It does not implement streaming STT/TTS, neural VAD, full-duplex transport, automatic language detection, verified Hinglish quality or production-quality Hindi speech.
- It does not change guest audio permissions, retention/deletion policy or public contracts.
- Backend/browser tests and exact-head CI must pass before runtime implementation can be called accepted. Physical browser/device microphone and voice-quality acceptance remain separate.

## Current acceptance gates

1. Verify exact branch head and CI for the complete branch.
2. Review adapter code and automated tests.
3. Coordinate the UI integration with Chat 02 without editing its files from this workstream.
4. Test microphone permission-denial/recovery and real `en-IN` / `hi-IN` behavior in supported browsers/devices.
5. Preserve text-only operation and existing audio asset authorization.


## Phase 2 completion increment — recognition metadata and recovery

The follow-on hardening adds:
- Native confidence when the browser exposes it, without inventing a confidence score when unavailable.
- Capture-start and last-result wall-clock timestamps for diagnostics and caller-side latency measurement.
- Bounded exponential retry for transient `network` / `unknown` recognition failures; permission denial, service denial, unsupported runtime and missing audio capture fail closed.
- Single delivery of fatal recognition errors rather than duplicate reporting from both `onerror` and `onend`.
- Unicode-safe transcript submission using NFC normalization and outer-whitespace trimming, without transliterating or translating code-switched content.
- Playwright coverage for confidence/timestamps, retry limits, permission failure and multilingual text preservation.

This remains browser Web Speech recognition. Browser-vendor processing and language/accuracy variability are disclosed; this does not claim an offline/local recognizer or a hosted provider-independent streaming STT service.
