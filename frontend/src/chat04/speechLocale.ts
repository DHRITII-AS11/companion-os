import type { SpeechLocale } from "./speechRecognition";

const SUPPORTED_LOCALES = new Set<SpeechLocale>([
  "en-IN",
  "hi-IN",
  "en-US",
  "en-GB",
]);

function supportedLocale(value: string | null | undefined): SpeechLocale | null {
  const normalized = value?.trim() as SpeechLocale | undefined;
  return normalized && SUPPORTED_LOCALES.has(normalized) ? normalized : null;
}

/**
 * Resolve a deterministic speech locale without language inference.
 * An explicitly selected but unsupported user locale returns null so callers
 * can keep text mode available and request a supported manual selection.
 */
export function resolveSpeechLocale(
  userLocale?: string | null,
  characterLocale?: string | null,
  fallback: SpeechLocale = "en-IN",
): SpeechLocale | null {
  if (userLocale?.trim()) return supportedLocale(userLocale);
  return supportedLocale(characterLocale) ?? fallback;
}
