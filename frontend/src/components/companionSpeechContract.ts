export const COMPANION_SPEECH_EVENT_V1 = "companion:speech.v1" as const;

export type CompanionSpeechVisemeV1 = {
  at_ms: number;
  duration_ms: number;
  viseme: "aa" | "ee" | "oh" | "fv" | "mbp" | "rest";
};

export type CompanionSpeechEventV1 = {
  version: 1;
  event_id: string;
  occurred_at: string;
  correlation_id: string;
  sequence: number;
  character_id: number;
} & (
  | {
      kind: "segment";
      audio_element: HTMLAudioElement;
      segment_index: number;
      segment_start_ms: number;
      duration_ms: number;
      visemes: CompanionSpeechVisemeV1[];
      language: string;
      cue_source: "forced_alignment" | "estimated_phoneme" | "estimated_grapheme" | "browser_boundary";
    }
  | {
      kind: "browser_boundary";
      text: string;
      char_index: number;
      char_length: number;
    }
  | {
      kind: "state";
      state: "started" | "ended" | "interrupted" | "error" | "fallback";
      reason?: string;
    }
);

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
  const event = value as Record<string, any>;
  if (event.version !== 1 ||
      typeof event.event_id !== "string" || !event.event_id || event.event_id.length > 128 ||
      typeof event.occurred_at !== "string" || !Number.isFinite(Date.parse(event.occurred_at)) ||
      typeof event.correlation_id !== "string" || !event.correlation_id ||
      !Number.isSafeInteger(event.sequence) || event.sequence < 0 ||
      !Number.isSafeInteger(event.character_id) || event.character_id <= 0) return false;
  if (event.kind === "state") {
    return ["started", "ended", "interrupted", "error", "fallback"].includes(event.state) &&
      (event.reason === undefined || typeof event.reason === "string");
  }
  if (event.kind === "browser_boundary") {
    return typeof event.text === "string" &&
      Number.isSafeInteger(event.char_index) && event.char_index >= 0 &&
      Number.isSafeInteger(event.char_length) && event.char_length >= 0;
  }
  if (event.kind === "segment") {
    return typeof HTMLAudioElement !== "undefined" && event.audio_element instanceof HTMLAudioElement &&
      Number.isSafeInteger(event.segment_index) && event.segment_index >= 0 &&
      Number.isFinite(event.segment_start_ms) && event.segment_start_ms >= 0 &&
      Number.isFinite(event.duration_ms) && event.duration_ms >= 0 &&
      typeof event.language === "string" &&
      ["forced_alignment", "estimated_phoneme", "estimated_grapheme", "browser_boundary"].includes(event.cue_source) &&
      Array.isArray(event.visemes) && event.visemes.length <= 4000 && event.visemes.every((cue: any) =>
        Number.isFinite(cue?.at_ms) && cue.at_ms >= 0 &&
        Number.isFinite(cue?.duration_ms) && cue.duration_ms > 0 &&
        ["aa", "ee", "oh", "fv", "mbp", "rest"].includes(cue.viseme));
  }
  return false;
}
