import type { SpeechLocale } from "./speechRecognition";

export type SpeechVisemeCue = {
  at_ms: number;
  duration_ms: number;
  viseme: "aa" | "ee" | "oh" | "fv" | "mbp" | "rest";
  phoneme?: string;
};

export type CharacterSpeechMetadata = {
  engine: string;
  language: string;
  duration_ms: number;
  visemes: SpeechVisemeCue[];
  alignment_mode: string;
  warning: string | null;
  browser_speech_fallback: boolean;
};

type SpeechSynthesisResponse = CharacterSpeechMetadata & {
  character_id: number;
  audio_id: string | null;
  audio_url: string | null;
};

export type SpeechOutputSession = { stop(): void };
export type SpeechOutputCallbacks = {
  onStart?: () => void;
  onEnd?: () => void;
  onError?: (error: unknown) => void;
  onMetadata?: (metadata: CharacterSpeechMetadata) => void;
  onFallback?: (reason: string) => void;
};

export type SpeechOutputRuntime = {
  synthesize: (characterId: number, text: string, locale: SpeechLocale, signal: AbortSignal) => Promise<SpeechSynthesisResponse>;
  fetchAudio: (path: string, signal: AbortSignal) => Promise<Blob>;
  createAudio: (url: string) => HTMLAudioElement;
  createObjectURL: (blob: Blob) => string;
  revokeObjectURL: (url: string) => void;
  speakBrowser: (text: string, locale: SpeechLocale, callbacks: Pick<SpeechOutputCallbacks, "onStart" | "onEnd" | "onError">) => SpeechOutputSession | null;
};

const AUDIO_PATH = /^\/api\/v1\/character-studio\/audio\/[0-9a-f-]{36}\.wav$/i;
const AUTH_FAILURE = (error: unknown) => {
  if (!error || typeof error !== "object" || !("status" in error)) return false;
  const status = (error as { status?: unknown }).status;
  return status === 401 || status === 403;
};

const defaultRuntime: SpeechOutputRuntime = {
  synthesize: async (characterId, text, locale, signal) => {
    const { api } = await import("../api");
    return api.post<SpeechSynthesisResponse>(
      "/api/v1/character-studio/avatar/speak",
      { character_id: characterId, text, language: locale },
      { signal, timeoutMs: 90_000 },
    );
  },
  fetchAudio: async (path, signal) => {
    const { api } = await import("../api");
    const response = await api.response(path, { method: "GET", signal }, 60_000);
    return response.blob();
  },
  createAudio: (url) => new Audio(url),
  createObjectURL: (blob) => URL.createObjectURL(blob),
  revokeObjectURL: (url) => URL.revokeObjectURL(url),
  speakBrowser: (text, locale, callbacks) => {
    if (typeof window === "undefined" || !("speechSynthesis" in window) || typeof SpeechSynthesisUtterance === "undefined") return null;
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = locale;
    utterance.onstart = () => callbacks.onStart?.();
    utterance.onend = () => callbacks.onEnd?.();
    utterance.onerror = (event) => callbacks.onError?.(event);
    window.speechSynthesis.speak(utterance);
    return { stop: () => window.speechSynthesis.cancel() };
  },
};

function isSafeAudioPath(value: string | null): value is string {
  return Boolean(value && AUDIO_PATH.test(value));
}

/**
 * Reuses Character Studio's existing synthesis endpoint and actor-protected
 * audio route. No second TTS service, token transport or audio asset store.
 * If the local engine explicitly reports browser fallback, the browser voice
 * is used; authorization failures are never hidden by fallback.
 */
export function createCharacterSpeechOutput(
  characterId: number,
  runtime: SpeechOutputRuntime = defaultRuntime,
) {
  if (!Number.isInteger(characterId) || characterId <= 0) {
    throw new Error("A valid Character Studio character ID is required.");
  }

  return {
    speak(text: string, locale: SpeechLocale, callbacks: SpeechOutputCallbacks = {}): SpeechOutputSession {
      if (!text.trim() || text.length > 12_000) {
        callbacks.onError?.(new Error("Speech text must contain 1–12,000 characters."));
        return { stop() {} };
      }
      const request = new AbortController();
      let stopped = false;
      let completed = false;
      let active: SpeechOutputSession | null = null;
      let objectUrl: string | null = null;

      const revoke = () => {
        if (!objectUrl) return;
        runtime.revokeObjectURL(objectUrl);
        objectUrl = null;
      };
      const finish = () => {
        if (completed || stopped) return;
        completed = true;
        revoke();
        callbacks.onEnd?.();
      };
      const fail = (error: unknown) => {
        if (completed || stopped) return;
        completed = true;
        try { active?.stop(); } catch { /* Cleanup must not suppress the output error. */ }
        active = null;
        revoke();
        callbacks.onError?.(error);
      };

      const useBrowserFallback = (reason: string) => {
        if (stopped || completed) return;
        try { active?.stop(); } catch { /* Continue with the browser fallback. */ }
        active = null;
        revoke();
        callbacks.onFallback?.(reason);
        try {
          const browser = runtime.speakBrowser(text, locale, {
            onStart: () => { if (!stopped && !completed) callbacks.onStart?.(); },
            onEnd: finish,
            onError: fail,
          });
          if (!browser) {
            fail(new Error("Neither local audio playback nor browser speech synthesis is available."));
            return;
          }
          active = browser;
        } catch (error) {
          fail(error);
        }
      };

      const playLocalAudio = (blob: Blob) => {
        if (stopped || completed) return;
        objectUrl = runtime.createObjectURL(blob);
        const audio = runtime.createAudio(objectUrl);
        let localEnded = false;
        const release = () => {
          if (localEnded) return;
          localEnded = true;
          audio.onplay = null;
          audio.onended = null;
          audio.onerror = null;
          audio.pause();
          audio.removeAttribute("src");
          audio.load();
          revoke();
        };
        audio.onplay = () => { if (!stopped && !completed) callbacks.onStart?.(); };
        audio.onended = () => {
          if (localEnded || stopped || completed) return;
          release();
          finish();
        };
        audio.onerror = () => {
          if (localEnded || stopped || completed) return;
          release();
          useBrowserFallback("Local speech audio could not be played.");
        };
        active = {
          stop: () => {
            release();
          },
        };
        try {
          const result = audio.play();
          if (result && typeof result.catch === "function") {
            result.catch(() => {
              if (localEnded || stopped || completed) return;
              release();
              useBrowserFallback("Local speech playback was blocked or unavailable.");
            });
          }
        } catch {
          release();
          useBrowserFallback("Local speech playback was blocked or unavailable.");
        }
      };

      const run = async () => {
        try {
          const result = await runtime.synthesize(characterId, text, locale, request.signal);
          if (stopped || request.signal.aborted) return;
          callbacks.onMetadata?.(result);
          if (result.browser_speech_fallback || !isSafeAudioPath(result.audio_url)) {
            useBrowserFallback(result.warning || "A local speech engine is not configured.");
            return;
          }
          try {
            const blob = await runtime.fetchAudio(result.audio_url, request.signal);
            if (stopped || request.signal.aborted) return;
            if (!(blob instanceof Blob) || blob.size === 0) {
              useBrowserFallback("The local speech endpoint returned an empty audio asset.");
              return;
            }
            playLocalAudio(blob);
          } catch (error) {
            if (stopped || request.signal.aborted) return;
            if (AUTH_FAILURE(error)) {
              fail(error);
              return;
            }
            useBrowserFallback("The generated speech asset could not be retrieved.");
          }
        } catch (error) {
          if (stopped || request.signal.aborted) return;
          if (AUTH_FAILURE(error)) {
            fail(error);
            return;
          }
          useBrowserFallback("The local speech service is unavailable.");
        }
      };

      void run();
      return {
        stop() {
          if (stopped || completed) return;
          stopped = true;
          request.abort();
          try { active?.stop(); } catch { /* Continue releasing owned resources. */ }
          active = null;
          revoke();
        },
      };
    },
  };
}
