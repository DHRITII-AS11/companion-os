# WS-01 Phase 10 — Web Integration

## Scope

Phase 10 integrates the existing single Three.js Companion runtime with the current
Companion OS web application. It does not add a second renderer, alter landing-page
composition, replace Chat 03 intelligence/task-state ownership, or change Chat 04
speech generation.

## Integration contract

The web application and Character Studio now use one typed bridge for the existing
renderer event boundary:

- `companion-load-model`: bounded GLB/GLTF file handoff.
- `companion-speak`: validated text plus optional audio, viseme cues and provenance.
- `companion-interrupt`: playback interruption command.
- `companion-voice-activity`: boolean microphone activity state.

The bridge preserves the existing event names and payload compatibility so the
renderer remains the sole owner of WebGL, GLTF loading, animation, expressions and
viseme playback. Model files are limited to supported extensions and 100 MiB at the
web handoff boundary. Speech payloads are bounded and malformed envelopes are rejected;
the renderer continues to perform its own cue normalization and audio URL checks.

## Application wiring

The Companion workspace uses the bridge for browser speech, microphone lifecycle and
manual model import. Character Studio uses the same bridge for exported GLB loading,
speech synthesis playback, tutor responses and forced-alignment playback. This removes
ad-hoc event construction from both UI surfaces without moving their existing backend
or product responsibilities.

## Verification

- Node unit tests cover model validation, payload bounds, cue/provenance preservation,
  interruption and voice-activity dispatch.
- Existing generated-GLB browser acceptance continues to exercise the actual renderer,
  Character Studio export flow and playback event consumer.
- No approvals, visual calibration or merge are part of this implementation phase.
