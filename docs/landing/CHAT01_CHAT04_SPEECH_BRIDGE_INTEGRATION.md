# Chat 01 × Chat 04 — single-owner speech renderer integration

**Status:** implementation candidate; exact-head CI and independent acceptance pending.  
**Renderer owner:** Chat 01. **Voice/controller owner:** Chat 04. **Task-admission seam:** Chat 03.  
**Candidate base:** Chat 02 × Chat 05 authenticated Landing shell PR #103.

## Contract and playback ownership

The existing Chat 01 versioned speech event is `companion:speech.v1`. The integration extends it with a typed, character-bound segment envelope carrying:
- version, event ID, utterance correlation ID, monotonically increasing per-utterance sequence and character ID;
- the exact `HTMLAudioElement` already created and played by Chat 04;
- segment index and cumulative segment start offset;
- cumulative viseme cue timestamps, duration, language and cue provenance.

The audio owner is Chat 04's `createCharacterSpeechOutput`. It synthesizes, fetches, creates, plays, pauses and releases each audio element/object URL. Chat 01's `Companion3D` only observes the same element's `currentTime` and applies the matching viseme. It never constructs a second `Audio`, calls `play()`, replaces audio handlers or revokes the URL.

For each segment, Chat 04 emits the element before playback starts. The renderer computes the utterance clock as:

`segment_start_ms + audio_element.currentTime * 1000`

Viseme cues are already shifted into that cumulative utterance timeline by Chat 04. The renderer therefore remains synchronized across chunk boundaries without resetting the cue timeline.

## Browser speech fallback

When Chat 04's output adapter falls back to the browser speech engine, that same adapter owns the browser utterance. It forwards native speech boundary indices through the versioned renderer event; Chat 01 updates mouth articulation from those boundary events. The renderer does not create a second browser utterance.

## Interruption, errors and cleanup

- Controller barge-in/stop emits an `interrupted` state event, then stops the Chat 04 output session.
- The same audio element is paused and released by its owner; the renderer clears its clock/cues and returns the avatar to a listening/rest pose.
- Playback failures emit a fallback/error state and preserve the existing Chat 04 authorization-failure behavior.
- Event IDs are deduplicated; sequence numbers are monotonic per utterance; events are bound to the selected character ID and dispatched to a per-character `EventTarget`, avoiding cross-character/global renderer fan-out.
- Character selection changes and Character Studio unmount dispose the voice controller and output session; renderer listeners are removed on unmount.

## Character Studio composition and task admission

The integration is mounted only in the existing authenticated Character Studio workspace. The selected character's existing numeric ID is passed to the Chat 04 speech output and included in the Landing task's `client_context`.

Voice recognition remains display-only until the user explicitly confirms the transcript. Confirmed text is admitted through the existing authenticated Landing API:
1. create an owned Landing conversation;
2. submit a task with a visible-ASCII idempotency key, `execution_preference: suggest_only`, and `surface/character_id` context;
3. poll the owner-scoped task and conversation endpoints for the assistant response;
4. on controller abort/barge-in, request cancellation of the admitted task.

The client does not grant capability permissions, choose a principal, or authorize execution. The server remains authoritative. Guest voice sessions are not added.

## Automated coverage

`frontend/tests/e2e/chat04-chat01-speech-bridge.spec.ts` exercises the real Character Studio component, voice controller, Landing task-admission adapter, chunked Chat 04 speech output, and Chat 01 Three.js renderer in the browser. It verifies:
- two speech chunks share the same output-owned audio element with one `play()` call per segment;
- the second segment uses the cumulative 900 ms offset and the renderer observes that same audio clock;
- task admission uses the authenticated conversation/task routes, an idempotency key, the selected character ID and suggest-only policy;
- VAD barge-in interrupts the output and renderer clock before another segment starts;
- unmounting Character Studio releases active playback.

Existing Chat 04 controller, speech-output and metrics tests remain in place. Human microphone/device/browser sign-off remains a separate release gate.
