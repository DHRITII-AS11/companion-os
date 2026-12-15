# Chat 04 — Phase 2 Runtime Implementation Record

**Workstream:** Voice, Speech and Multilingual Engineering  
**Authorization:** Chat 00 Phase 1 architecture approval and runtime authorization, recorded in issue #45 comment 7726144100.  
**Accepted design baseline:** `049e3031214524e47d451bfad0a34a00c57534a9`  
**Runtime work branch:** `feat/chat04-phase2-voice-runtime`  
**Status:** Isolated implementation increment committed; integration and runtime acceptance remain pending.

## Scope implemented

- Added `frontend/src/chat04/speechRecognition.ts`, a Chat 04-owned, framework-independent browser SpeechRecognition adapter.
- Added `frontend/src/chat04/speechRecognition.test.ts` for support detection, interim/final transcript separation, permission error normalization, session termination and unsupported-runtime handling.
- Added backend regression coverage in `backend/tests/test_workstream4_companion_voice_creator.py` for speech request bounds and generated audio registration/download using the existing Character Studio service/routes.
- Reused existing speech service, API routes and asset store. No new API endpoint, task status, event schema, model client, authentication transport or audio store was introduced.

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
