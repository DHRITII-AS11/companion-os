/**
 * Chat 04-owned browser speech recognition adapter.
 *
 * This module intentionally has no React, UI, API-client, auth or task-admission
 * dependency. The owning UI workstream can compose it with its existing composer.
 * Browser SpeechRecognition may use browser-vendor services; callers must disclose
 * that behavior to users and never treat interim text as a submitted message.
 */

export type SpeechLocale = "en-IN" | "hi-IN" | "en-US" | "en-GB";

export type SpeechTranscript = {
  /** Finalized text accumulated for this capture session. */
  finalText: string;
  /** Current interim hypothesis. Display-only; never submit it. */
  interimText: string;
  /** Locale requested from the browser recognition engine. */
  locale: SpeechLocale;
  /** Native confidence for the most recent finalized result, when exposed. */
  confidence?: number | null;
  /** Browser wall-clock timestamp for capture start and most recent result. */
  captureStartedAt?: number | null;
  lastResultAt?: number | null;
};

export type SpeechRecognitionFailure =
  | "unsupported"
  | "not-allowed"
  | "service-not-allowed"
  | "audio-capture"
  | "network"
  | "no-speech"
  | "aborted"
  | "unknown";

export type SpeechRecognitionResult = {
  transcript: SpeechTranscript;
  error?: SpeechRecognitionFailure;
};

type NativeAlternative = { transcript?: string; confidence?: number };
type NativeResult = { isFinal: boolean; 0?: NativeAlternative };
type NativeResultEvent = { results: ArrayLike<NativeResult>; resultIndex?: number };
type NativeErrorEvent = { error?: string };
type NativeRecognition = {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  maxAlternatives: number;
  onstart: (() => void) | null;
  onspeechstart: (() => void) | null;
  onspeechend: (() => void) | null;
  onresult: ((event: NativeResultEvent) => void) | null;
  onerror: ((event: NativeErrorEvent) => void) | null;
  onend: (() => void) | null;
  start(): void;
  stop(): void;
  abort(): void;
};

type NativeRecognitionConstructor = new () => NativeRecognition;

type RecognitionWindow = Window & {
  SpeechRecognition?: NativeRecognitionConstructor;
  webkitSpeechRecognition?: NativeRecognitionConstructor;
};

export type SpeechRecognitionSession = {
  stop(): void;
  abort(): void;
  readonly active: boolean;
};

export type SpeechRecognitionOptions = { continuous?: boolean };

export type SpeechRecognitionCallbacks = {
  onStart?: () => void;
  onSpeechStart?: () => void;
  onSpeechEnd?: () => void;
  onTranscript?: (transcript: SpeechTranscript) => void;
  onError?: (error: SpeechRecognitionFailure) => void;
  onEnd?: (result: SpeechRecognitionResult) => void;
};

const FAILURE_CODES = new Set<SpeechRecognitionFailure>([
  "not-allowed",
  "service-not-allowed",
  "audio-capture",
  "network",
  "no-speech",
  "aborted",
  "unsupported",
]);

export function speechRecognitionAvailable(
  target: Window = window,
): boolean {
  const host = target as RecognitionWindow;
  return Boolean(host.SpeechRecognition || host.webkitSpeechRecognition);
}

function getRecognitionConstructor(
  target: Window,
): NativeRecognitionConstructor | null {
  const host = target as RecognitionWindow;
  return host.SpeechRecognition || host.webkitSpeechRecognition || null;
}

function normalizeFailure(value: unknown): SpeechRecognitionFailure {
  const key = typeof value === "string" ? value : "unknown";
  return FAILURE_CODES.has(key as SpeechRecognitionFailure)
    ? (key as SpeechRecognitionFailure)
    : "unknown";
}

/**
 * Starts one explicit, foreground recognition session.
 * The API only returns transcript data; it never submits messages or invokes
 * a backend endpoint. Callers must use finalText after their own confirmation UX.
 */
export function startSpeechRecognition(
  locale: SpeechLocale,
  callbacks: SpeechRecognitionCallbacks,
  target: Window = window,
  options: SpeechRecognitionOptions = {},
): SpeechRecognitionSession | null {
  const Constructor = getRecognitionConstructor(target);
  if (!Constructor) {
    callbacks.onError?.("unsupported");
    return null;
  }

  let native: NativeRecognition;
  try {
    native = new Constructor();
  } catch {
    callbacks.onError?.("unknown");
    return null;
  }

  let isActive = false;
  let ended = false;
  let finalText = "";
  let interimText = "";
  let confidence: number | null = null;
  let captureStartedAt: number | null = null;
  let lastResultAt: number | null = null;
  let failure: SpeechRecognitionFailure | undefined;

  const snapshot = (): SpeechTranscript => ({
    finalText,
    interimText,
    locale,
    confidence,
    captureStartedAt,
    lastResultAt,
  });

  const finish = () => {
    if (ended) return;
    ended = true;
    isActive = false;
    callbacks.onEnd?.({ transcript: snapshot(), error: failure });
  };

  native.lang = locale;
  native.continuous = options.continuous ?? false;
  native.interimResults = true;
  native.maxAlternatives = 1;

  native.onstart = () => {
    if (ended) return;
    isActive = true;
    captureStartedAt = Date.now();
    callbacks.onStart?.();
  };

  native.onspeechstart = () => {
    if (!ended) callbacks.onSpeechStart?.();
  };

  native.onspeechend = () => {
    if (!ended) callbacks.onSpeechEnd?.();
  };

  native.onresult = (event) => {
    if (ended) return;

    let currentInterim = "";
    let newFinal = "";
    let latestConfidence: number | null = null;
    // SpeechRecognition result lists are cumulative. Process only the changed
    // suffix, otherwise prior final hypotheses are appended repeatedly.
    const firstChanged = Math.max(0, Math.min(
      Number.isInteger(event.resultIndex) ? Number(event.resultIndex) : 0,
      event.results.length,
    ));
    for (let index = 0; index < event.results.length; index += 1) {
      const result = event.results[index];
      const text = String(result?.[0]?.transcript ?? "").trim();
      if (!text) continue;
      if (result.isFinal) {
        if (index >= firstChanged) {
          newFinal += (newFinal ? " " : "") + text;
          const value = result[0]?.confidence;
          if (typeof value === "number" && Number.isFinite(value) && value >= 0 && value <= 1) latestConfidence = value;
        }
      } else {
        // Interim results before resultIndex are unchanged but still belong
        // in the current display hypothesis.
        currentInterim += (currentInterim ? " " : "") + text;
      }
    }

    if (newFinal) finalText = [finalText, newFinal].filter(Boolean).join(" ").trim();
    interimText = currentInterim;
    if (latestConfidence !== null) confidence = latestConfidence;
    lastResultAt = Date.now();
    callbacks.onTranscript?.(snapshot());
  };

  native.onerror = (event) => {
    failure = normalizeFailure(event.error);
    callbacks.onError?.(failure);
  };

  native.onend = finish;

  try {
    native.start();
  } catch {
    failure = "unknown";
    callbacks.onError?.(failure);
    finish();
  }

  return {
    stop() {
      if (ended) return;
      try {
        native.stop();
      } catch {
        finish();
      }
    },
    abort() {
      if (ended) return;
      try {
        native.abort();
      } catch {
        finish();
      }
    },
    get active() {
      return isActive && !ended;
    },
  };
}
