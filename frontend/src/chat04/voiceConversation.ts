import { preserveSpeechTranscript } from "./speechLocale";
import type { CharacterSpeechMetadata } from "./speechOutput";
import { VoiceMetricsCollector, type VoiceMetricsSnapshot } from "./voiceMetrics";
import { startSileroVoiceActivityDetection, type VoiceActivityCallbacks, type VoiceActivitySession } from "./sileroVad";
import {
  startSpeechRecognition,
  type SpeechLocale,
  type SpeechRecognitionFailure,
  type SpeechRecognitionSession,
  type SpeechTranscript,
} from "./speechRecognition";

export type VoiceConversationState =
  | "idle"
  | "listening"
  | "transcribing"
  | "awaiting_confirmation"
  | "understanding"
  | "speaking"
  | "interrupted"
  | "paused"
  | "disconnected"
  | "completed"
  | "failed";

export type SpeechOutputSession = { stop(): void };
export type SpeechOutputCallbacks = {
  onStart?: () => void;
  onEnd?: () => void;
  onError?: (error: unknown) => void;
  onMetadata?: (metadata: CharacterSpeechMetadata) => void;
  onFallback?: (reason: string) => void;
  onBufferingDelay?: (delayMs: number) => void;
  onAudioElement?: (audio: HTMLAudioElement, metadata: CharacterSpeechMetadata) => void;
  onBrowserBoundary?: (detail: { text: string; charIndex: number; charLength: number }) => void;
};

export type VoiceConversationCallbacks = {
  onStateChange?: (state: VoiceConversationState) => void;
  onTranscript?: (transcript: SpeechTranscript) => void;
  onTranscriptReady?: (text: string) => void;
  onAssistantText?: (text: string) => void;
  onInterrupted?: () => void;
  onSpeechMetadata?: (metadata: CharacterSpeechMetadata) => void;
  onSpeechAudio?: (audio: HTMLAudioElement, metadata: CharacterSpeechMetadata) => void;
  onSpeechBrowserBoundary?: (detail: { text: string; charIndex: number; charLength: number }) => void;
  onSpeechFallback?: (reason: string) => void;
  onError?: (error: SpeechRecognitionFailure | "response-failed" | "speech-output-failed") => void;
  onVoiceActivityError?: (error: Error) => void;
  onMetricsSnapshot?: (snapshot: VoiceMetricsSnapshot) => void;
};

export type VoiceConversationOptions = {
  locale: SpeechLocale;
  /** Existing Chat 03/task-admission adapter. This controller never creates a task API. */
  submitUserText: (text: string, signal: AbortSignal) => Promise<string>;
  /** Existing speech-output adapter, e.g. the Companion playback bridge. */
  speak: (text: string, locale: SpeechLocale, callbacks: SpeechOutputCallbacks) => SpeechOutputSession | null;
  callbacks?: VoiceConversationCallbacks;
  recognitionTarget?: Window;
  speechEndDebounceMs?: number;
  /** Consecutive transient recognition failures before capture fails closed. */
  maxRecognitionRetries?: number;
  recognitionRetryBaseMs?: number;
  /** Silero VAD v6 runs in parallel with recognition and TTS for acoustic barge-in. */
  enableNeuralVAD?: boolean;
  /** Test/host injection point; defaults to the Silero VAD v6 browser runtime. */
  voiceActivityFactory?: (callbacks: VoiceActivityCallbacks) => Promise<VoiceActivitySession>;
  /** Optional in-memory collector; no telemetry is exported by this controller. */
  metrics?: VoiceMetricsCollector;
};

/**
 * Coordinates one foreground voice conversation over existing speech and
 * response adapters. It deliberately owns no UI, auth, task state, API route,
 * model client, audio store or avatar renderer.
 *
 * Browser speechstart/speechend events provide best-effort activity signals;
 * availability and echo-cancellation behavior vary by browser/device. This is
 * not a promise of hardware-independent neural VAD or true acoustic full duplex.
 */
export class VoiceConversationController {
  private readonly options: VoiceConversationOptions;
  private readonly callbacks: VoiceConversationCallbacks;
  private readonly metrics: VoiceMetricsCollector;
  private transcriptionTimer: (() => number) | null = null;
  private audioStartTimer: (() => number) | null = null;
  private speechEndScheduledAt: number | null = null;
  private recognition: SpeechRecognitionSession | null = null;
  private voiceActivity: VoiceActivitySession | null = null;
  private voiceActivityPending = false;
  private voiceActivityGeneration = 0;
  private output: SpeechOutputSession | null = null;
  private request: AbortController | null = null;
  private state: VoiceConversationState = "idle";
  private running = false;
  private disposed = false;
  private turn = 0;
  private recognitionRetryCount = 0;
  private finalText = "";
  private consumedFinalChars = 0;
  private interimText = "";
  private confidence: number | null = null;
  private captureStartedAt: number | null = null;
  private lastResultAt: number | null = null;
  private pendingTranscript = "";
  private speechEndTimer: ReturnType<typeof setTimeout> | null = null;
  private restartTimer: ReturnType<typeof setTimeout> | null = null;

  constructor(options: VoiceConversationOptions) {
    this.options = options;
    this.callbacks = options.callbacks ?? {};
    this.metrics = options.metrics ?? new VoiceMetricsCollector();
  }

  get currentState(): VoiceConversationState {
    return this.state;
  }

  /** Numeric-only in-memory performance aggregates for the host diagnostics UI. */
  get metricsSnapshot(): VoiceMetricsSnapshot {
    return this.metrics.snapshot();
  }

  private recordMetric(name: Parameters<VoiceMetricsCollector["record"]>[0], value: number): void {
    if (!this.metrics.record(name, value)) return;
    this.callbacks.onMetricsSnapshot?.(this.metrics.snapshot());
  }

  private incrementMetric(name: "session_disconnects" | "recognition_failures" | "speech_output_failures"): void {
    if (!this.metrics.increment(name)) return;
    this.callbacks.onMetricsSnapshot?.(this.metrics.snapshot());
  }

  get transcript(): SpeechTranscript {
    return {
      finalText: this.finalText,
      interimText: this.interimText,
      locale: this.options.locale,
      confidence: this.confidence,
      captureStartedAt: this.captureStartedAt,
      lastResultAt: this.lastResultAt,
    };
  }

  get pendingText(): string {
    return this.pendingTranscript;
  }

  start(): boolean {
    if (this.disposed || this.running) return false;
    this.running = true;
    this.setState("listening");
    this.startNeuralVAD();
    return this.startRecognition();
  }

  pause(): void {
    if (this.disposed || !this.running) return;
    this.running = false;
    this.clearTimers();
    this.stopNeuralVAD();
    this.cancelTurn();
    this.recognition?.abort();
    this.recognition = null;
    this.stopOutput();
    this.setState("paused");
  }

  resume(): boolean {
    if (this.disposed || this.running) return false;
    this.running = true;
    this.setState("listening");
    this.startNeuralVAD();
    return this.startRecognition();
  }

  disconnect(): void {
    if (this.disposed) return;
    this.incrementMetric("session_disconnects");
    this.running = false;
    this.clearTimers();
    this.stopNeuralVAD();
    this.cancelTurn();
    this.recognition?.abort();
    this.recognition = null;
    this.stopOutput();
    this.setState("disconnected");
  }

  reconnect(): boolean {
    if (this.disposed || this.running) return false;
    this.running = true;
    this.setState("listening");
    this.startNeuralVAD();
    return this.startRecognition();
  }

  stop(): void {
    if (this.disposed) return;
    this.running = false;
    this.clearTimers();
    this.stopNeuralVAD();
    this.cancelTurn();
    this.recognition?.stop();
    this.recognition = null;
    this.stopOutput();
    this.pendingTranscript = "";
    this.setState("completed");
  }

  dispose(): void {
    if (this.disposed) return;
    this.stop();
    this.disposed = true;
  }

  cancelPendingTranscript(): void {
    if (!this.pendingTranscript) return;
    this.pendingTranscript = "";
    if (this.running && !this.recognition?.active) this.startRecognition();
    if (this.running) this.startNeuralVAD();
    this.setState(this.running ? "listening" : "paused");
  }

  async confirmTranscript(editedText?: string): Promise<boolean> {
    if (this.disposed || !this.running || !this.pendingTranscript) return false;
    const text = preserveSpeechTranscript(editedText ?? this.pendingTranscript);
    if (!text) return false;

    this.pendingTranscript = "";
    this.consumedFinalChars = this.finalText.length;
    if (!this.recognition?.active) this.startRecognition();
    this.startNeuralVAD();
    const turn = ++this.turn;
    this.request?.abort();
    const request = new AbortController();
    this.request = request;
    this.setState("understanding");

    try {
      const responseText = (await this.options.submitUserText(text, request.signal)).trim();
      if (request.signal.aborted || turn !== this.turn || this.disposed) return false;
      this.request = null;
      if (!responseText) {
        this.setState("listening");
        return true;
      }

      this.callbacks.onAssistantText?.(responseText);
      if (!this.recognition?.active) this.startRecognition();
      this.startOutput(responseText, turn);
      return true;
    } catch {
      if (request.signal.aborted || turn !== this.turn || this.disposed) return false;
      this.request = null;
      this.callbacks.onError?.("response-failed");
      this.setState("failed");
      return false;
    }
  }

  private startRecognition(): boolean {
    if (!this.running || this.disposed || this.recognition?.active) return true;
    // Each native recognition instance owns a fresh cumulative result list.
    this.finalText = "";
    this.interimText = "";
    this.confidence = null;
    this.captureStartedAt = null;
    this.lastResultAt = null;
    this.consumedFinalChars = 0;
    this.transcriptionTimer = this.metrics.startTimer();
    const session = startSpeechRecognition(
      this.options.locale,
      {
        onStart: () => {
          if (this.state === "idle" || this.state === "paused" || this.state === "disconnected") {
            this.setState("listening");
          }
        },
        onSpeechStart: () => this.handleSpeechStart(),
        onSpeechEnd: () => this.scheduleSpeechEnd(),
        onTranscript: (transcript) => {
          if (transcript.finalText || transcript.interimText) {
            if (this.transcriptionTimer) {
              this.recordMetric("time_to_first_transcription_ms", this.transcriptionTimer());
              this.transcriptionTimer = null;
            }
          }
          this.finalText = transcript.finalText;
          this.interimText = transcript.interimText;
          this.callbacks.onTranscript?.(transcript);
          if (this.state === "listening") this.setState("transcribing");
        },
        onError: (error) => this.handleRecognitionError(error),
        onEnd: (result) => {
          this.finalText = result.transcript.finalText;
          this.interimText = result.transcript.interimText;
          this.confidence = result.transcript.confidence ?? null;
          this.captureStartedAt = result.transcript.captureStartedAt ?? null;
          this.lastResultAt = result.transcript.lastResultAt ?? null;
          this.recognition = null;
          if (this.running && result.transcript.finalText.length > this.consumedFinalChars) this.scheduleSpeechEnd();
          if (result.error && (result.error === "not-allowed" || result.error === "service-not-allowed" || result.error === "audio-capture" || result.error === "unsupported")) {
            this.running = false;
            this.setState("failed");
            return;
          }
          if (result.error === "network" || result.error === "unknown") {
            this.recognitionRetryCount += 1;
            const requestedRetries = this.options.maxRecognitionRetries ?? 3;
            const maxRetries = Number.isFinite(requestedRetries) ? Math.max(0, Math.floor(requestedRetries)) : 3;
            if (this.recognitionRetryCount > maxRetries) {
              this.running = false;
              this.setState("failed");
              return;
            }
            this.setState("listening");
            const requestedBase = this.options.recognitionRetryBaseMs ?? 500;
            const base = Number.isFinite(requestedBase) ? Math.max(1, requestedBase) : 500;
            this.scheduleRecognitionRestart(Math.min(base * (2 ** (this.recognitionRetryCount - 1)), 4000));
            return;
          }
          if (this.running && !this.disposed && this.state !== "awaiting_confirmation") this.scheduleRecognitionRestart();
        },
      },
      this.options.recognitionTarget ?? window,
      { continuous: true },
    );
    if (!session) {
      this.running = false;
      this.setState("failed");
      return false;
    }
    this.recognition = session;
    return true;
  }

  private startNeuralVAD(): void {
    if (this.options.enableNeuralVAD === false || !this.running || this.disposed || this.voiceActivity || this.voiceActivityPending) return;
    const generation = ++this.voiceActivityGeneration;
    this.voiceActivityPending = true;
    const factory = this.options.voiceActivityFactory ?? startSileroVoiceActivityDetection;
    void factory({
      onSpeechStart: () => {
        if (generation === this.voiceActivityGeneration && this.running && !this.disposed) {
          this.handleSpeechStart();
        }
      },
      onSpeechEnd: () => {
        if (generation === this.voiceActivityGeneration && this.running && !this.disposed) {
          this.scheduleSpeechEnd();
        }
      },
      onError: (error) => {
        if (generation === this.voiceActivityGeneration && !this.disposed) {
          this.callbacks.onVoiceActivityError?.(error);
        }
      },
    }).then((session) => {
      if (generation !== this.voiceActivityGeneration || !this.running || this.disposed) {
        session.stop();
        return;
      }
      this.voiceActivityPending = false;
      this.voiceActivity = session;
    }).catch((error: unknown) => {
      if (generation !== this.voiceActivityGeneration || this.disposed) return;
      this.voiceActivityPending = false;
      this.callbacks.onVoiceActivityError?.(
        error instanceof Error ? error : new Error("Neural voice activity detection failed to initialize."),
      );
      // Browser-native speech events remain a degraded fallback; recognition
      // and text input continue to work without the neural model.
    });
  }

  private stopNeuralVAD(): void {
    this.voiceActivityGeneration += 1;
    this.voiceActivityPending = false;
    try { this.voiceActivity?.stop(); } catch { /* Release controller state even on device errors. */ }
    this.voiceActivity = null;
  }

  private handleSpeechStart(): void {
    if (!this.running || this.disposed) return;
    if (this.state === "speaking" || this.state === "understanding") {
      const interruptionStartedAt = Date.now();
      this.cancelTurn();
      this.stopOutput();
      this.recordMetric("interruption_latency_ms", Math.max(0, Date.now() - interruptionStartedAt));
      this.callbacks.onInterrupted?.();
      this.setState("interrupted");
    }
    if (this.state !== "awaiting_confirmation") this.setState("transcribing");
  }

  private scheduleSpeechEnd(): void {
    if (!this.running || this.disposed) return;
    this.speechEndScheduledAt = Date.now();
    if (this.speechEndTimer) clearTimeout(this.speechEndTimer);
    this.speechEndTimer = setTimeout(() => {
      this.speechEndTimer = null;
      if (this.speechEndScheduledAt !== null) {
        this.recordMetric("end_of_speech_detection_delay_ms", Math.max(0, Date.now() - this.speechEndScheduledAt));
        this.speechEndScheduledAt = null;
      }
      const delta = this.finalText.slice(this.consumedFinalChars).trim();
      if (delta) {
        this.pendingTranscript = delta;
        this.consumedFinalChars = this.finalText.length;
        this.callbacks.onTranscriptReady?.(delta);
        this.setState("awaiting_confirmation");
        this.stopNeuralVAD();
        // Stop capture while the user reviews/confirms this utterance. Capture
        // restarts immediately after confirmation or explicit cancellation.
        this.recognition?.stop();
        this.recognition = null;
      } else if (this.state === "transcribing") {
        this.setState("listening");
      }
    }, this.options.speechEndDebounceMs ?? 250);
  }

  private handleRecognitionError(error: SpeechRecognitionFailure): void {
    this.incrementMetric("recognition_failures");
    this.callbacks.onError?.(error);
    if (error === "not-allowed" || error === "service-not-allowed" || error === "audio-capture" || error === "unsupported") {
      this.running = false;
      this.setState("failed");
    }
  }

  private scheduleRecognitionRestart(delayMs = 300): void {
    if (this.restartTimer) clearTimeout(this.restartTimer);
    this.restartTimer = setTimeout(() => {
      this.restartTimer = null;
      if (!this.running || this.disposed || this.recognition || this.state === "awaiting_confirmation") return;
      // A new native session starts with a fresh cumulative result list.
      this.finalText = "";
      this.interimText = "";
      this.consumedFinalChars = 0;
      this.startRecognition();
    }, delayMs);
  }

  private startOutput(text: string, turn: number): void {
    this.stopOutput();
    this.audioStartTimer = this.metrics.startTimer();
    let output: SpeechOutputSession | null = null;
    let finishedSynchronously = false;
    let failedSynchronously = false;
    const callbacks: SpeechOutputCallbacks = {
      onStart: () => {
        if (turn === this.turn && !this.disposed) {
          if (this.audioStartTimer) {
            this.recordMetric("time_to_first_audio_ms", this.audioStartTimer());
            this.audioStartTimer = null;
          }
          this.setState("speaking");
        }
      },
      onEnd: () => {
        if (turn !== this.turn || this.disposed) return;
        finishedSynchronously = true;
        this.output = null;
        this.setState("listening");
      },
      onMetadata: (metadata) => {
        if (turn === this.turn && !this.disposed) this.callbacks.onSpeechMetadata?.(metadata);
      },
      onAudioElement: (audio, metadata) => {
        if (turn === this.turn && !this.disposed) this.callbacks.onSpeechAudio?.(audio, metadata);
      },
      onBrowserBoundary: (detail) => {
        if (turn === this.turn && !this.disposed) this.callbacks.onSpeechBrowserBoundary?.(detail);
      },
      onBufferingDelay: (delayMs) => {
        if (turn === this.turn && !this.disposed) this.recordMetric("audio_buffering_delay_ms", delayMs);
      },
      onFallback: (reason) => {
        if (turn === this.turn && !this.disposed) this.callbacks.onSpeechFallback?.(reason);
      },
      onError: () => {
        if (turn !== this.turn || this.disposed) return;
        failedSynchronously = true;
        this.output = null;
        this.incrementMetric("speech_output_failures");
        this.callbacks.onError?.("speech-output-failed");
        this.setState("listening");
      },
    };

    try {
      output = this.options.speak(text, this.options.locale, callbacks);
    } catch {
      failedSynchronously = true;
      this.incrementMetric("speech_output_failures");
      this.callbacks.onError?.("speech-output-failed");
      this.setState("listening");
    }

    this.output = finishedSynchronously || failedSynchronously ? null : output;
    if (!output && !failedSynchronously) {
      this.incrementMetric("speech_output_failures");
      this.callbacks.onError?.("speech-output-failed");
      this.setState("listening");
    }
  }

  private cancelTurn(): void {
    this.turn += 1;
    this.request?.abort();
    this.request = null;
  }

  private stopOutput(): void {
    this.output?.stop();
    this.output = null;
  }

  private setState(state: VoiceConversationState): void {
    if (this.state === state) return;
    this.state = state;
    this.callbacks.onStateChange?.(state);
  }

  private clearTimers(): void {
    if (this.speechEndTimer) clearTimeout(this.speechEndTimer);
    if (this.restartTimer) clearTimeout(this.restartTimer);
    this.speechEndTimer = null;
    this.restartTimer = null;
  }
}
