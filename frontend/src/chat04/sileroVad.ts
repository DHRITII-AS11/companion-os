/**
 * Silero neural voice activity detection for explicit foreground voice sessions.
 *
 * The pinned browser runtime/model are loaded lazily only after the caller starts
 * a voice session. Microphone segments are consumed in-memory by Silero and
 * discarded; this adapter never uploads or persists raw microphone audio.
 */
export type VoiceActivityProbabilities = {
  isSpeech: number;
  notSpeech: number;
};

export type VoiceActivityCallbacks = {
  onSpeechStart?: () => void;
  onSpeechEnd?: (durationMs: number) => void;
  onProbability?: (probabilities: VoiceActivityProbabilities) => void;
  onError?: (error: Error) => void;
};

export type VoiceActivitySession = {
  stop(): void;
  readonly active: boolean;
};

type SileroMicVAD = {
  start(): void;
  pause(): void;
  readonly listening?: boolean;
};

type SileroVadConstructor = {
  new: (options: Record<string, unknown>) => Promise<SileroMicVAD>;
};

type SileroGlobal = {
  MicVAD?: SileroVadConstructor;
};

declare global {
  interface Window {
    vad?: SileroGlobal;
  }
}

const VAD_VERSION = "0.0.31";
const ONNX_VERSION = "1.22.0";
const VAD_CDN = `https://cdn.jsdelivr.net/npm/@ricky0123/vad-web@${VAD_VERSION}/dist/`;
const ONNX_CDN = `https://cdn.jsdelivr.net/npm/onnxruntime-web@${ONNX_VERSION}/dist/`;

let runtimePromise: Promise<SileroVadConstructor> | null = null;

function loadScript(target: Window, src: string, marker: string): Promise<void> {
  const existing = target.document.querySelector<HTMLScriptElement>(`script[data-chat04="${marker}"]`);
  if (existing?.dataset.loaded === "true") return Promise.resolve();
  if (existing) {
    return new Promise((resolve, reject) => {
      existing.addEventListener("load", () => resolve(), { once: true });
      existing.addEventListener("error", () => reject(new Error(`Unable to load ${marker} runtime.`)), { once: true });
    });
  }
  return new Promise((resolve, reject) => {
    const script = target.document.createElement("script");
    script.async = true;
    script.src = src;
    script.dataset.chat04 = marker;
    script.onload = () => {
      script.dataset.loaded = "true";
      resolve();
    };
    script.onerror = () => {
      script.remove();
      reject(new Error(`Unable to load ${marker} runtime.`));
    };
    target.document.head.appendChild(script);
  });
}

async function loadSileroRuntime(target: Window): Promise<SileroVadConstructor> {
  if (!runtimePromise) {
    runtimePromise = (async () => {
      await loadScript(target, `${ONNX_CDN}ort.wasm.min.js`, "onnx-runtime");
      await loadScript(target, `${VAD_CDN}bundle.min.js`, "silero-vad");
      const constructor = target.vad?.MicVAD;
      if (!constructor) throw new Error("Silero VAD runtime loaded without exposing MicVAD.");
      return constructor;
    })().catch((error) => {
      runtimePromise = null;
      throw error;
    });
  }
  return runtimePromise;
}

/**
 * Starts Silero VAD v6 on a microphone stream. Call only from an explicit
 * user-initiated voice action on HTTPS or localhost.
 */
export async function startSileroVoiceActivityDetection(
  callbacks: VoiceActivityCallbacks = {},
  target: Window = window,
): Promise<VoiceActivitySession> {
  if (!target.isSecureContext && target.location.hostname !== "localhost") {
    throw new Error("Neural voice detection requires HTTPS or localhost.");
  }
  if (!target.navigator.mediaDevices?.getUserMedia) {
    throw new Error("This browser does not provide microphone capture.");
  }

  let stopped = false;
  let vad: SileroMicVAD | null = null;
  const Constructor = await loadSileroRuntime(target);
  if (stopped) return { stop() {}, get active() { return false; } };

  vad = await Constructor.new({
    model: "v6",
    processorType: "AudioWorklet",
    positiveSpeechThreshold: 0.45,
    negativeSpeechThreshold: 0.3,
    redemptionMs: 420,
    preSpeechPadMs: 240,
    minSpeechMs: 160,
    getStream: () => target.navigator.mediaDevices.getUserMedia({
      audio: {
        channelCount: 1,
        echoCancellation: true,
        noiseSuppression: true,
        autoGainControl: true,
      },
    }),
    onSpeechRealStart: () => {
      if (!stopped) callbacks.onSpeechStart?.();
    },
    onSpeechEnd: (audio: Float32Array) => {
      if (!stopped) callbacks.onSpeechEnd?.(Math.round((audio.length / 16000) * 1000));
      // Audio is intentionally not retained or transmitted by this adapter.
    },
    onFrameProcessed: (probabilities: VoiceActivityProbabilities) => {
      if (!stopped) callbacks.onProbability?.(probabilities);
    },
    onVADMisfire: () => undefined,
  });

  if (stopped) {
    vad.pause();
    return { stop() {}, get active() { return false; } };
  }
  vad.start();

  return {
    stop() {
      if (stopped) return;
      stopped = true;
      try { vad?.pause(); } catch { /* Always make the session inactive. */ }
      vad = null;
    },
    get active() {
      return !stopped && Boolean(vad?.listening);
    },
  };
}
