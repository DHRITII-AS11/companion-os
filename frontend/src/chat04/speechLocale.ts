import type { SpeechLocale } from "./speechRecognition";

const LOCALE_BY_KEY: Record<string, SpeechLocale> = {
  "en-in": "en-IN",
  "hi-in": "hi-IN",
  "en-us": "en-US",
  "en-gb": "en-GB",
};
const SUPPORTED_LOCALES = new Set<SpeechLocale>(Object.values(LOCALE_BY_KEY));

function supportedLocale(value: string | null | undefined): SpeechLocale | null {
  const key = value?.trim().replace(/_/g, "-").toLowerCase();
  return key ? LOCALE_BY_KEY[key] ?? null : null;
}

/**
 * Resolve a deterministic speech locale without language inference.
 * Explicit user choice wins; character preference is only a default.
 * Unsupported explicit user choice returns null instead of silently relabeling.
 */
export function resolveSpeechLocale(
  userLocale?: string | null,
  characterLocale?: string | null,
  fallback: SpeechLocale = "en-IN",
): SpeechLocale | null {
  if (userLocale?.trim()) return supportedLocale(userLocale);
  return supportedLocale(characterLocale) ?? (SUPPORTED_LOCALES.has(fallback) ? fallback : null);
}

export type SpeechScriptProfile = "hindi" | "latin" | "mixed" | "other";

/**
 * Advisory script classification only. It never changes the selected locale,
 * translates text, or claims automatic language identification.
 */
export function classifySpeechText(text: string): SpeechScriptProfile {
  const hasDevanagari = /[\u0900-\u097f]/u.test(text);
  const hasLatin = /[A-Za-z]/u.test(text);
  if (hasDevanagari && hasLatin) return "mixed";
  if (hasDevanagari) return "hindi";
  if (hasLatin) return "latin";
  return "other";
}

/**
 * Preserve the user's words and script. NFC normalization only combines
 * canonically equivalent Unicode sequences; it does not transliterate,
 * translate, or rewrite Hindi-English code-switching.
 */
export function preserveSpeechTranscript(text: string): string {
  return text.normalize("NFC").trim();
}
