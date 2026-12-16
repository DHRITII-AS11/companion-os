import { createCharacterSpeechOutput, type CharacterSpeechMetadata } from "./speechOutput";
import type { SpeechLocale } from "./speechRecognition";
import type { SpeechOutputCallbacks, SpeechOutputSession } from "./voiceConversation";
import {
  dispatchCompanionSpeechEvent,
  newCompanionSpeechId,
  type CompanionSpeechEventV1,
} from "../components/companionSpeechContract";

/**
 * Binds Chat 04's output adapter to the Chat 01 renderer without creating a
 * second audio source. The speech output owns playback; the renderer observes
 * that exact HTMLAudioElement.currentTime as its viseme clock.
 */
export function createRendererBoundSpeechOutput(
  characterId: number,
  target: EventTarget,
): (text: string, locale: SpeechLocale, callbacks: SpeechOutputCallbacks) => SpeechOutputSession {
  if (!Number.isSafeInteger(characterId) || characterId <= 0) {
    throw new Error("A valid selected Character Studio character ID is required.");
  }

  return (text, locale, callbacks) => {
    const utteranceId = newCompanionSpeechId();
    let sequence = 0;
    let stopped = false;
    const emit = (event: Omit<CompanionSpeechEventV1, "schema" | "event_id" | "utterance_id" | "sequence" | "character_id">) => {
      if (stopped && event.type !== "state") return;
      dispatchCompanionSpeechEvent(target, {
        ...event,
        schema: "companion-speech.v1",
        event_id: newCompanionSpeechId(),
        utterance_id: utteranceId,
        sequence: sequence++,
        character_id: characterId,
      } as CompanionSpeechEventV1);
    };

    const output = createCharacterSpeechOutput(characterId).speak(text, locale, {
      ...callbacks,
      onAudioElement: (audio: HTMLAudioElement, metadata: CharacterSpeechMetadata) => {
        emit({
          type: "segment",
          audio_element: audio,
          segment_index: metadata.segment_index ?? 0,
          segment_start_ms: metadata.segment_start_ms ?? 0,
          duration_ms: metadata.duration_ms,
          visemes: metadata.visemes.map(cue => ({
            at_ms: cue.at_ms,
            duration_ms: cue.duration_ms,
            viseme: cue.viseme,
          })),
          language: metadata.language,
          alignment_mode: metadata.alignment_mode,
        });
        callbacks.onAudioElement?.(audio, metadata);
      },
      onBrowserBoundary: (detail) => {
        emit({
          type: "browser_boundary",
          text: detail.text,
          char_index: detail.charIndex,
          char_length: detail.charLength,
        });
        callbacks.onBrowserBoundary?.(detail);
      },
      onStart: () => {
        emit({ type: "state", state: "started" });
        callbacks.onStart?.();
      },
      onEnd: () => {
        emit({ type: "state", state: "ended" });
        callbacks.onEnd?.();
      },
      onError: (error) => {
        emit({ type: "state", state: "error", reason: error instanceof Error ? error.message : "speech_output_failed" });
        callbacks.onError?.(error);
      },
      onFallback: (reason) => {
        emit({ type: "state", state: "fallback", reason });
        callbacks.onFallback?.(reason);
      },
    });

    return {
      stop() {
        if (stopped) return;
        emit({ type: "state", state: "interrupted" });
        stopped = true;
        output.stop();
      },
    };
  };
}
