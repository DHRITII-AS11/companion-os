import { createCharacterSpeechOutput, type CharacterSpeechMetadata, type SpeechOutputRuntime } from "./speechOutput";
import type { SpeechLocale } from "./speechRecognition";
import type { SpeechOutputCallbacks, SpeechOutputSession } from "./voiceConversation";
import {
  dispatchCompanionSpeechEvent,
  newCompanionSpeechId,
  type CompanionSpeechEventV1,
} from "../components/companionSpeechContract";

type SpeechEventPayload =
  | Omit<Extract<CompanionSpeechEventV1, { kind: "segment" }>, "version" | "event_id" | "occurred_at" | "correlation_id" | "sequence" | "character_id">
  | Omit<Extract<CompanionSpeechEventV1, { kind: "browser_boundary" }>, "version" | "event_id" | "occurred_at" | "correlation_id" | "sequence" | "character_id">
  | Omit<Extract<CompanionSpeechEventV1, { kind: "state" }>, "version" | "event_id" | "occurred_at" | "correlation_id" | "sequence" | "character_id">;

const cueSource = (alignmentMode: string): "forced_alignment" | "estimated_phoneme" | "estimated_grapheme" | "browser_boundary" => {
  if (alignmentMode === "montreal-forced-aligner") return "forced_alignment";
  if (alignmentMode === "phonemizer-estimated") return "estimated_phoneme";
  return "estimated_grapheme";
};

/**
 * Chat 04 owns and plays each HTMLAudioElement. Chat 01 observes that same
 * element's currentTime; this adapter never constructs a second audio source.
 */
export function createRendererBoundSpeechOutput(
  characterId: number,
  target: EventTarget,
  runtime?: SpeechOutputRuntime,
): (text: string, locale: SpeechLocale, callbacks: SpeechOutputCallbacks) => SpeechOutputSession {
  if (!Number.isSafeInteger(characterId) || characterId <= 0) {
    throw new Error("A valid selected Character Studio character ID is required.");
  }

  return (text, locale, callbacks) => {
    const utteranceId = newCompanionSpeechId();
    let sequence = 0;
    let stopped = false;
    const emit = (payload: SpeechEventPayload) => {
      if (stopped && payload.kind !== "state") return;
      dispatchCompanionSpeechEvent(target, {
        ...payload,
        version: 1,
        event_id: newCompanionSpeechId(),
        occurred_at: new Date().toISOString(),
        correlation_id: utteranceId,
        sequence: sequence++,
        character_id: characterId,
      } as CompanionSpeechEventV1);
    };

    const output = createCharacterSpeechOutput(characterId, runtime).speak(text, locale, {
      ...callbacks,
      onAudioElement: (audio: HTMLAudioElement, metadata: CharacterSpeechMetadata) => {
        emit({
          kind: "segment",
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
          cue_source: cueSource(metadata.alignment_mode),
        });
        callbacks.onAudioElement?.(audio, metadata);
      },
      onBrowserBoundary: (detail) => {
        emit({
          kind: "browser_boundary",
          text: detail.text,
          char_index: detail.charIndex,
          char_length: detail.charLength,
        });
        callbacks.onBrowserBoundary?.(detail);
      },
      onStart: () => {
        emit({ kind: "state", state: "started" });
        callbacks.onStart?.();
      },
      onEnd: () => {
        emit({ kind: "state", state: "ended" });
        callbacks.onEnd?.();
      },
      onError: (error) => {
        emit({ kind: "state", state: "error", reason: error instanceof Error ? error.message : "speech_output_failed" });
        callbacks.onError?.(error);
      },
      onFallback: (reason) => {
        emit({ kind: "state", state: "fallback", reason });
        callbacks.onFallback?.(reason);
      },
    });

    return {
      stop() {
        if (stopped) return;
        emit({ kind: "state", state: "interrupted" });
        stopped = true;
        output.stop();
      },
    };
  };
}
