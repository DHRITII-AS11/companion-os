export const COMPANION_SPEECH_EVENT_V1 = "companion-speech.v1" as const;

export type CompanionSpeechVisemeV1 = {
  at_ms: number;
  duration_ms: number;
  viseme: "aa" | "ee" | "oh" | "fv" | "mbp" | "rest";
};

type CompanionSpeechEventBaseV1 = {
  schema: typeof COMPANION_SPEECH_EVENT_V1;
  event_id: string;
  utterance_id: string;
  sequence: number;
  character_id: number;
};

export type CompanionSpeechSegmentEventV1 = CompanionSpeechEventBaseV1 & {
  type: "segment";
  audio_element: HTMLAudioElement;
  segment_index: number;
  segment_start_ms: number;
  duration_ms: number;
  visemes: CompanionSpeechVisemeV1[];
  language: string;
  alignment_mode: string;
};

export type CompanionSpeechBoundaryEventV1 = CompanionSpeechEventBaseV1 & {
  type: "browser_boundary";
  text: string;
  char_index: number;
  char_length: number;
};

export type CompanionSpeechStateEventV1 = CompanionSpeechEventBaseV1 & {
  type: "state";
  state: "started" | "ended" | "interrupted" | "error" | "fallback";
  reason?: string;
};

export type CompanionSpeechEventV1 =
  | CompanionSpeechSegmentEventV1
  | CompanionSpeechBoundaryEventV1
  | CompanionSpeechStateEventV1;

export function newCompanionSpeechId(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") return crypto.randomUUID();
  return `speech-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

export function dispatchCompanionSpeechEvent(target: EventTarget, detail: CompanionSpeechEventV1): boolean {
  if (!target || typeof target.dispatchEvent !== "function") return false;
  return target.dispatchEvent(new CustomEvent<CompanionSpeechEventV1>(COMPANION_SPEECH_EVENT_V1, { detail }));
}

export function isCompanionSpeechEventV1(value: unknown): value is CompanionSpeechEventV1 {
  if (!value || typeof value !== "object") return false;
  const event = value as Partial<CompanionSpeechEventV1>;
  if (event.schema !== COMPANION_SPEECH_EVENT_V1 ||
      typeof event.event_id !== "string" || !event.event_id ||
      typeof event.utterance_id !== "string" || !event.utterance_id ||
      !Number.isSafeInteger(event.sequence) || (event.sequence ?? -1) < 0 ||
      !Number.isSafeInteger(event.character_id) || (event.character_id ?? 0) <= 0) return false;
  if (event.type === "state") {
    return ["started", "ended", "interrupted", "error", "fallback"].includes(String(event.state));
  }
  if (event.type === "browser_boundary") {
    return typeof event.text === "string" && Number.isSafeInteger(event.char_index) &&
      Number.isSafeInteger(event.char_length) && (event.char_index ?? -1) >= 0 && (event.char_length ?? -1) >= 0;
  }
  if (event.type === "segment") {
    return typeof HTMLAudioElement !== "undefined" && event.audio_element instanceof HTMLAudioElement &&
      Number.isSafeInteger(event.segment_index) && (event.segment_index ?? -1) >= 0 &&
      Number.isFinite(event.segment_start_ms) && (event.segment_start_ms ?? -1) >= 0 &&
      Number.isFinite(event.duration_ms) && (event.duration_ms ?? -1) >= 0 &&
      typeof event.language === "string" && typeof event.alignment_mode === "string" &&
      Array.isArray(event.visemes) && event.visemes.every(cue =>
        Number.isFinite(cue.at_ms) && cue.at_ms >= 0 &&
        Number.isFinite(cue.duration_ms) && cue.duration_ms > 0 &&
        ["aa", "ee", "oh", "fv", "mbp", "rest"].includes(cue.viseme));
  }
  return false;
}
