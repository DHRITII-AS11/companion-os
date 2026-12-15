export const COMPANION_EVENTS: Readonly<{
  loadModel: "companion-load-model";
  speak: "companion-speak";
  interrupt: "companion-interrupt";
  voiceActivity: "companion-voice-activity";
}>;
export function emitCompanionModel(target: EventTarget, file: File): boolean;
export type CompanionSpeechDetail = {
  text: string;
  lang?: string;
  audioUrl?: string;
  visemes?: Array<{ atMs: number; durationMs?: number; viseme: string }>;
  cueSource?: string;
  correlationId?: string;
  emotion?: string;
  gesture?: string;
};
export function emitCompanionSpeech(target: EventTarget, detail: CompanionSpeechDetail): boolean;
export function emitCompanionInterrupt(target: EventTarget): boolean;
export function emitCompanionVoiceActivity(target: EventTarget, active: boolean): boolean;
