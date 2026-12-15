import { expect, test } from "@playwright/test";
import { VoiceConversationController, type SpeechOutputCallbacks } from "../../src/chat04/voiceConversation";
import type { VoiceActivityCallbacks } from "../../src/chat04/sileroVad";
import { VoiceMetricsCollector } from "../../src/chat04/voiceMetrics";

class FakeRecognition {
  lang = "";
  continuous = false;
  interimResults = false;
  maxAlternatives = 0;
  onstart: (() => void) | null = null;
  onspeechstart: (() => void) | null = null;
  onspeechend: (() => void) | null = null;
  onresult: ((event: any) => void) | null = null;
  onerror: ((event: any) => void) | null = null;
  onend: (() => void) | null = null;
  stopped = false;
  aborted = false;
  start() { this.onstart?.(); }
  stop() { this.stopped = true; this.onend?.(); }
  abort() { this.aborted = true; this.onend?.(); }
  speechStart() { this.onspeechstart?.(); }
  speechEnd() { this.onspeechend?.(); }
  result(text: string) {
    this.onresult?.({ resultIndex: 0, results: [{ isFinal: true, 0: { transcript: text, confidence: 0.87 } }] });
  }
}
function recognitionTarget(fake: FakeRecognition): Window {
  return { SpeechRecognition: function () { return fake; } } as unknown as Window;
}
const wait = (ms = 5) => new Promise((resolve) => setTimeout(resolve, ms));

test.describe("Chat 04 real-time voice conversation controller", () => {
  test("confirms final speech, sends accepted text and speaks the response", async () => {
    const recognition = new FakeRecognition();
    const states: string[] = [];
    const submitted: string[] = [];
    const readyTranscripts: string[] = [];
    const speechEngines: string[] = [];
    let outputCallbacks: SpeechOutputCallbacks | undefined;
    const controller = new VoiceConversationController({
      locale: "en-IN",
      enableNeuralVAD: false,
      recognitionTarget: recognitionTarget(recognition),
      speechEndDebounceMs: 1,
      submitUserText: async (text) => { submitted.push(text); return "Here is the answer."; },
      speak: (_text, _locale, callbacks) => {
        outputCallbacks = callbacks;
        return { stop() {} };
      },
      callbacks: { onStateChange: (state) => states.push(state), onTranscriptReady: (text) => readyTranscripts.push(text), onSpeechMetadata: (metadata) => speechEngines.push(metadata.engine) },
    });

    expect(controller.start()).toBe(true);
    expect(recognition.continuous).toBe(true);
    recognition.speechStart();
    recognition.result("Explain vector databases");
    recognition.speechEnd();
    await wait();

    expect(controller.currentState).toBe("awaiting_confirmation");
    expect(controller.pendingText).toBe("Explain vector databases");
    expect(controller.transcript.confidence).toBe(0.87);
    expect(controller.transcript.captureStartedAt).toBeGreaterThan(0);
    expect(controller.transcript.lastResultAt).toBeGreaterThan(0);
    expect(readyTranscripts).toEqual(["Explain vector databases"]);
    expect(await controller.confirmTranscript("Explain vector databases simply")).toBe(true);
    expect(submitted).toEqual(["Explain vector databases simply"]);
    expect(controller.currentState).toBe("understanding");
    outputCallbacks?.onMetadata?.({ engine: "piper", language: "en-IN", duration_ms: 1000, visemes: [], alignment_mode: "estimated", warning: null, browser_speech_fallback: false });
    outputCallbacks?.onStart?.();
    expect(speechEngines).toEqual(["piper"]);
    expect(controller.currentState).toBe("speaking");
    outputCallbacks?.onEnd?.();
    expect(controller.currentState).toBe("listening");
    expect(states).toContain("awaiting_confirmation");
    expect(states).toContain("speaking");
    controller.stop();
  });

  test("barge-in stops output and cancels an in-flight response turn", async () => {
    const recognition = new FakeRecognition();
    let outputStopped = false;
    let signal: AbortSignal | undefined;
    let interrupted = 0;
    let outputCallbacks: SpeechOutputCallbacks | undefined;
    const controller = new VoiceConversationController({
      locale: "hi-IN",
      enableNeuralVAD: false,
      recognitionTarget: recognitionTarget(recognition),
      speechEndDebounceMs: 1,
      submitUserText: async (_text, requestSignal) => {
        signal = requestSignal;
        return "A spoken answer.";
      },
      speak: (_text, _locale, callbacks) => {
        outputCallbacks = callbacks;
        return { stop() { outputStopped = true; } };
      },
      callbacks: { onInterrupted: () => { interrupted += 1; } },
    });

    controller.start();
    recognition.speechStart();
    recognition.result("पहला सवाल");
    recognition.speechEnd();
    await wait();
    await controller.confirmTranscript();
    outputCallbacks?.onStart?.();
    expect(controller.currentState).toBe("speaking");

    recognition.speechStart();
    expect(outputStopped).toBe(true);
    expect(signal?.aborted).toBe(false);
    expect(interrupted).toBe(1);
    expect(controller.currentState).toBe("transcribing");
    controller.stop();
  });

  test("barge-in aborts an in-flight response before speech playback begins", async () => {
    const recognition = new FakeRecognition();
    let requestSignal: AbortSignal | undefined;
    let resolveResponse: ((value: string) => void) | undefined;
    const controller = new VoiceConversationController({
      locale: "en-IN",
      enableNeuralVAD: false,
      recognitionTarget: recognitionTarget(recognition),
      speechEndDebounceMs: 1,
      submitUserText: (_text, signal) => {
        requestSignal = signal;
        return new Promise<string>((resolve) => { resolveResponse = resolve; });
      },
      speak: () => ({ stop() {} }),
    });
    controller.start();
    recognition.speechStart();
    recognition.result("Tell me about streaming audio");
    recognition.speechEnd();
    await wait();
    const pendingTurn = controller.confirmTranscript();
    await wait();
    expect(controller.currentState).toBe("understanding");
    recognition.speechStart();
    expect(requestSignal?.aborted).toBe(true);
    expect(controller.currentState).toBe("transcribing");
    resolveResponse?.("This late response must be ignored.");
    expect(await pendingTurn).toBe(false);
    controller.stop();
  });

  test("pause and disconnect stop capture/output and can resume safely", () => {
    const recognition = new FakeRecognition();
    const controller = new VoiceConversationController({
      locale: "en-IN",
      enableNeuralVAD: false,
      recognitionTarget: recognitionTarget(recognition),
      submitUserText: async () => "",
      speak: () => ({ stop() {} }),
    });
    controller.start();
    controller.pause();
    expect(recognition.aborted).toBe(true);
    expect(controller.currentState).toBe("paused");
    expect(controller.resume()).toBe(true);
    expect(controller.currentState).toBe("listening");
    controller.disconnect();
    expect(controller.currentState).toBe("disconnected");
    expect(controller.reconnect()).toBe(true);
    expect(controller.currentState).toBe("listening");
    controller.dispose();
    expect(controller.currentState).toBe("completed");
  });

  test("resets cumulative transcript offsets between confirmed turns", async () => {
    const recognition = new FakeRecognition();
    const controller = new VoiceConversationController({
      locale: "en-IN",
      enableNeuralVAD: false,
      recognitionTarget: recognitionTarget(recognition),
      speechEndDebounceMs: 1,
      submitUserText: async () => "",
      speak: () => null,
    });
    controller.start();
    recognition.speechStart();
    recognition.result("first turn");
    recognition.speechEnd();
    await wait();
    expect(controller.pendingText).toBe("first turn");
    expect(await controller.confirmTranscript()).toBe(true);
    recognition.speechStart();
    recognition.result("second turn");
    recognition.speechEnd();
    await wait();
    expect(controller.pendingText).toBe("second turn");
    controller.stop();
  });

  test("does not submit a transcript until the caller confirms it", async () => {
    const recognition = new FakeRecognition();
    let submissions = 0;
    const controller = new VoiceConversationController({
      locale: "en-IN",
      enableNeuralVAD: false,
      recognitionTarget: recognitionTarget(recognition),
      speechEndDebounceMs: 1,
      submitUserText: async () => { submissions += 1; return ""; },
      speak: () => null,
    });
    controller.start();
    recognition.speechStart();
    recognition.result("Do not submit this automatically");
    recognition.speechEnd();
    await wait();
    expect(submissions).toBe(0);
    controller.cancelPendingTranscript();
    expect(controller.pendingText).toBe("");
    expect(submissions).toBe(0);
    controller.stop();
  });
  test("bounds transient recognition network retries with backoff", async () => {
    const recognition = new FakeRecognition();
    const errors: string[] = [];
    const controller = new VoiceConversationController({
      locale: "en-IN",
      enableNeuralVAD: false,
      recognitionTarget: recognitionTarget(recognition),
      maxRecognitionRetries: 2,
      recognitionRetryBaseMs: 1,
      submitUserText: async () => "",
      speak: () => null,
      callbacks: { onError: (error) => errors.push(String(error)) },
    });
    controller.start();
    for (let attempt = 0; attempt < 3; attempt += 1) {
      recognition.onerror?.({ error: "network" });
      recognition.onend?.();
      await wait(5);
    }
    expect(errors).toEqual(["network", "network", "network"]);
    expect(controller.currentState).toBe("failed");
    controller.stop();
  });

  test("reports a fatal permission error only once", () => {
    const recognition = new FakeRecognition();
    const errors: string[] = [];
    const controller = new VoiceConversationController({
      locale: "en-IN",
      enableNeuralVAD: false,
      recognitionTarget: recognitionTarget(recognition),
      submitUserText: async () => "",
      speak: () => null,
      callbacks: { onError: (error) => errors.push(String(error)) },
    });
    controller.start();
    recognition.onerror?.({ error: "not-allowed" });
    recognition.onend?.();
    expect(errors).toEqual(["not-allowed"]);
    expect(controller.currentState).toBe("failed");
    controller.stop();
  });

  test("preserves Hindi-English text when submitting an edited transcript", async () => {
    const recognition = new FakeRecognition();
    const submitted: string[] = [];
    const controller = new VoiceConversationController({
      locale: "hi-IN",
      enableNeuralVAD: false,
      recognitionTarget: recognitionTarget(recognition),
      speechEndDebounceMs: 1,
      submitUserText: async (text) => { submitted.push(text); return ""; },
      speak: () => null,
    });
    controller.start();
    recognition.speechStart();
    recognition.result("Namaste दोस्त");
    recognition.speechEnd();
    await wait();
    await controller.confirmTranscript("  Hello दोस्त, कैसे हो?  ");
    expect(submitted).toEqual(["Hello दोस्त, कैसे हो?"]);
    controller.stop();
  });

  test("does not retain a speech session that ends synchronously during startup", async () => {
    const recognition = new FakeRecognition();
    let staleStopCalls = 0;
    const controller = new VoiceConversationController({
      locale: "en-IN",
      enableNeuralVAD: false,
      recognitionTarget: recognitionTarget(recognition),
      speechEndDebounceMs: 1,
      submitUserText: async () => "Instant response",
      speak: (_text, _locale, callbacks) => {
        callbacks.onEnd?.();
        return { stop() { staleStopCalls += 1; } };
      },
    });
    controller.start();
    recognition.speechStart();
    recognition.result("Say something");
    recognition.speechEnd();
    await wait();
    await controller.confirmTranscript();
    expect(controller.currentState).toBe("listening");
    controller.pause();
    expect(staleStopCalls).toBe(0);
    controller.stop();
  });

  test("runs neural VAD alongside TTS, uses it for barge-in and releases it on stop", async () => {
    const recognition = new FakeRecognition();
    let vadCallbacks: VoiceActivityCallbacks | undefined;
    let vadStops = 0;
    let outputStops = 0;
    let outputCallbacks: SpeechOutputCallbacks | undefined;
    const controller = new VoiceConversationController({
      locale: "en-IN",
      enableNeuralVAD: true,
      recognitionTarget: recognitionTarget(recognition),
      speechEndDebounceMs: 1,
      voiceActivityFactory: async (callbacks) => {
        vadCallbacks = callbacks;
        return { stop() { vadStops += 1; }, get active() { return vadStops === 0; } };
      },
      submitUserText: async () => "A full-duplex answer.",
      speak: (_text, _locale, callbacks) => {
        outputCallbacks = callbacks;
        return { stop() { outputStops += 1; } };
      },
    });

    controller.start();
    await wait();
    expect(vadCallbacks).toBeDefined();
    recognition.speechStart();
    recognition.result("Interrupt the assistant");
    recognition.speechEnd();
    await wait();
    await controller.confirmTranscript();
    outputCallbacks?.onStart?.();
    expect(controller.currentState).toBe("speaking");

    vadCallbacks?.onSpeechStart?.();
    expect(outputStops).toBe(1);
    expect(controller.currentState).toBe("transcribing");
    controller.stop();
    expect(vadStops).toBe(2);
  });

  test("records voice lifecycle latency and failure metrics without transcript data", async () => {
    const recognition = new FakeRecognition();
    const metrics = new VoiceMetricsCollector({ now: () => Date.now() });
    let outputCallbacks: SpeechOutputCallbacks | undefined;
    const snapshots: unknown[] = [];
    const controller = new VoiceConversationController({
      locale: "en-IN",
      enableNeuralVAD: false,
      metrics,
      recognitionTarget: recognitionTarget(recognition),
      speechEndDebounceMs: 2,
      submitUserText: async () => "Measured response",
      speak: (_text, _locale, callbacks) => {
        outputCallbacks = callbacks;
        return { stop() {} };
      },
      callbacks: { onMetricsSnapshot: (snapshot) => snapshots.push(snapshot) },
    });

    controller.start();
    recognition.result("private transcript must not enter metrics");
    recognition.speechEnd();
    await wait(8);
    expect(controller.metricsSnapshot.time_to_first_transcription_ms?.count).toBe(1);
    expect(controller.metricsSnapshot.end_of_speech_detection_delay_ms?.count).toBe(1);
    expect(await controller.confirmTranscript()).toBe(true);
    outputCallbacks?.onStart?.();
    expect(controller.metricsSnapshot.time_to_first_audio_ms?.count).toBe(1);
    outputCallbacks?.onError?.(new Error("playback failed"));
    expect(controller.metricsSnapshot.speech_output_failures?.count).toBe(1);
    recognition.onerror?.({ error: "network" });
    expect(controller.metricsSnapshot.recognition_failures?.count).toBe(1);
    controller.disconnect();
    expect(controller.metricsSnapshot.session_disconnects?.count).toBe(1);
    expect(snapshots.length).toBeGreaterThan(0);
    expect(JSON.stringify(controller.metricsSnapshot)).not.toContain("private transcript");
    controller.dispose();
  });

});
