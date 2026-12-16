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
  /** Internal chunk metadata; not a public event/schema contract. */
  streaming?: boolean;
  segment_index?: number;
  segment_start_ms?: number;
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
  onBufferingDelay?: (delayMs: number) => void;
  /** The exact audio element that this output adapter owns and plays. */
  onAudioElement?: (audio: HTMLAudioElement, metadata: CharacterSpeechMetadata) => void;
  /** Browser speech boundary from the same utterance; renderer must not synthesize a second utterance. */
  onBrowserBoundary?: (detail: { text: string; charIndex: number; charLength: number }) => void;
};

export type SpeechOutputRuntime = {
  synthesize: (characterId: number, text: string, locale: SpeechLocale, signal: AbortSignal) => Promise<SpeechSynthesisResponse>;
  fetchAudio: (path: string, signal: AbortSignal) => Promise<Blob>;
  createAudio: (url: string) => HTMLAudioElement;
  createObjectURL: (blob: Blob) => string;
  revokeObjectURL: (url: string) => void;
  speakBrowser: (text: string, locale: SpeechLocale, callbacks: Pick<SpeechOutputCallbacks, "onStart" | "onEnd" | "onError"> & { onBoundary?: (detail: { charIndex: number; charLength: number }) => void }) => SpeechOutputSession | null;
};

const AUDIO_PATH = /^\/api\/v1\/character-studio\/audio\/[0-9a-f-]{36}\.wav$/i;
const MAX_SEGMENT_CHARS = 240;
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
    utterance.onboundary = (event) => callbacks.onBoundary?.({ charIndex: event.charIndex, charLength: event.charLength || 0 });
    window.speechSynthesis.speak(utterance);
    return { stop: () => window.speechSynthesis.cancel() };
  },
};

function isSafeAudioPath(value: string | null): value is string {
  return Boolean(value && AUDIO_PATH.test(value));
}

/** Split at sentence/phrase boundaries first, then whitespace, without losing punctuation. */
export function splitSpeechIntoChunks(text: string, maxChars = MAX_SEGMENT_CHARS): string[] {
  const source = text.trim();
  if (!source) return [];
  const limit = Number.isFinite(maxChars) ? Math.max(40, Math.floor(maxChars)) : MAX_SEGMENT_CHARS;
  const chunks: string[] = [];
  let remaining = source;

  while (remaining.length > limit) {
    const window = remaining.slice(0, limit + 1);
    let boundary = -1;
    for (let index = window.length - 1; index >= Math.floor(limit * 0.55); index -= 1) {
      if (".!?।;:\n".includes(window[index])) {
        boundary = index + 1;
        break;
      }
    }
    if (boundary < Math.floor(limit * 0.55)) {
      boundary = window.lastIndexOf(" ");
    }
    if (boundary <= 0) boundary = limit;
    // Never split a UTF-16 surrogate pair.
    if (boundary < remaining.length && boundary > 0) {
      const before = remaining.charCodeAt(boundary - 1);
      const after = remaining.charCodeAt(boundary);
      if (before >= 0xd800 && before <= 0xdbff && after >= 0xdc00 && after <= 0xdfff) boundary -= 1;
    }
    const chunk = remaining.slice(0, boundary).trim();
    if (chunk) chunks.push(chunk);
    remaining = remaining.slice(boundary).trimStart();
  }
  if (remaining) chunks.push(remaining);
  return chunks;
}

/**
 * Reuses Character Studio's actor-protected WAV route. Long utterances are
 * synthesized as bounded sentence/phrase segments and each segment starts
 * playback as soon as its own synthesis/download completes. This is incremental
 * chunked synthesis/playback over the existing endpoint (not PCM/WebSocket
 * transport). The next segment is requested only after the current one ends.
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
      const chunks = splitSpeechIntoChunks(text);
      const request = new AbortController();
      let stopped = false;
      let completed = false;
      let active: SpeechOutputSession | null = null;
      let objectUrl: string | null = null;
      let segmentIndex = 0;
      let elapsedMs = 0;

      const revoke = () => {
        if (!objectUrl) return;
        try { runtime.revokeObjectURL(objectUrl); } finally { objectUrl = null; }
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
      const speakBrowserRemainder = (reason: string, firstUnspokenSegment: number) => {
        if (stopped || completed) return;
        try { active?.stop(); } catch { /* Continue with the fallback. */ }
        active = null;
        revoke();
        const remainder = chunks.slice(firstUnspokenSegment).join(" ").trim();
        if (!remainder) {
          finish();
          return;
        }
        callbacks.onFallback?.(reason);
        try {
          const browser = runtime.speakBrowser(remainder, locale, {
            onStart: () => { if (!stopped && !completed) callbacks.onStart?.(); },
            onEnd: finish,
            onError: fail,
            onBoundary: (detail) => callbacks.onBrowserBoundary?.({ text: remainder, ...detail }),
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

      const playLocalAudio = (blob: Blob, metadata: CharacterSpeechMetadata, onDone: () => void, onFailure: (alreadyStarted: boolean) => void) => {
        if (stopped || completed) return;
        objectUrl = runtime.createObjectURL(blob);
        const audio = runtime.createAudio(objectUrl);
        let released = false;
        let playbackStarted = false;
        const playRequestedAt = Date.now();
        const release = () => {
          if (released) return;
          released = true;
          audio.onplay = null;
          audio.onended = null;
          audio.onerror = null;
          try {
            audio.pause();
            audio.removeAttribute("src");
            audio.load();
          } finally {
            revoke();
          }
        };
        audio.onplay = () => {
          playbackStarted = true;
          if (!stopped && !completed) {
            callbacks.onBufferingDelay?.(Math.max(0, Date.now() - playRequestedAt));
            callbacks.onStart?.();
          }
        };
        audio.onended = () => {
          if (released || stopped || completed) return;
          release();
          active = null;
          onDone();
        };
        audio.onerror = () => {
          if (released || stopped || completed) return;
          release();
          active = null;
          onFailure(playbackStarted);
        };
        active = { stop: release };
        try { callbacks.onAudioElement?.(audio, metadata); } catch { /* Renderer observation must not own or interrupt audio playback. */ }
        try {
          const result = audio.play();
          if (result && typeof result.catch === "function") {
            result.catch(() => {
              if (released || stopped || completed) return;
              release();
              active = null;
              onFailure(playbackStarted);
            });
          }
        } catch {
          if (!released && !stopped && !completed) {
            release();
            active = null;
            onFailure(playbackStarted);
          }
        }
      };

      const runSegment = async (index: number): Promise<void> => {
        if (stopped || completed) return;
        if (index >= chunks.length) {
          finish();
          return;
        }
        segmentIndex = index;
        const segment = chunks[index];
        try {
          const result = await runtime.synthesize(characterId, segment, locale, request.signal);
          if (stopped || request.signal.aborted) return;
          const offset = elapsedMs;
          const metadata: CharacterSpeechMetadata = {
            engine: result.engine,
            language: result.language,
            duration_ms: result.duration_ms,
            visemes: result.visemes.map((cue) => ({ ...cue, at_ms: cue.at_ms + offset })),
            alignment_mode: result.alignment_mode,
            warning: result.warning,
            browser_speech_fallback: result.browser_speech_fallback,
            streaming: chunks.length > 1,
            segment_index: index,
            segment_start_ms: offset,
          };
          callbacks.onMetadata?.(metadata);

          if (result.browser_speech_fallback || !isSafeAudioPath(result.audio_url)) {
            speakBrowserRemainder(result.warning || "A local speech engine is not configured.", index);
            return;
          }

          let blob: Blob;
          try {
            blob = await runtime.fetchAudio(result.audio_url, request.signal);
          } catch (error) {
            if (stopped || request.signal.aborted) return;
            if (AUTH_FAILURE(error)) {
              fail(error);
              return;
            }
            speakBrowserRemainder("The generated speech segment could not be retrieved.", index);
            return;
          }
          if (stopped || request.signal.aborted) return;
          if (!(blob instanceof Blob) || blob.size === 0) {
            speakBrowserRemainder("The local speech service returned an empty audio segment.", index);
            return;
          }

          playLocalAudio(
            blob,
            metadata,
            () => {
              elapsedMs += Math.max(0, Number.isFinite(result.duration_ms) ? result.duration_ms : 0);
              void runSegment(index + 1);
            },
            (alreadyStarted) => speakBrowserRemainder(
              "Local speech playback failed; browser speech is continuing with the remaining text.",
              alreadyStarted ? index + 1 : index,
            ),
          );
        } catch (error) {
          if (stopped || request.signal.aborted) return;
          if (AUTH_FAILURE(error)) {
            fail(error);
            return;
          }
          speakBrowserRemainder("The local speech service is unavailable.", index);
        }
      };

      void runSegment(0);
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
