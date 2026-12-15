import { expect, test } from "@playwright/test";
import { VoiceConversationController, type SpeechOutputCallbacks } from "../../src/chat04/voiceConversation";
import { createCharacterSpeechOutput, type SpeechOutputRuntime } from "../../src/chat04/speechOutput";
import type { VoiceActivityCallbacks } from "../../src/chat04/sileroVad";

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
  start() { this.onstart?.(); }
  stop() { this.onend?.(); }
  abort() { this.onend?.(); }
  speechStart() { this.onspeechstart?.(); }
  speechEnd() { this.onspeechend?.(); }
  result(text: string) {
    this.onresult?.({ resultIndex: 0, results: [{ isFinal: true, 0: { transcript: text, confidence: 0.92 } }] });
  }
}

class FakeAudio {
  onplay: (() => void) | null = null;
  onended: (() => void) | null = null;
  onerror: (() => void) | null = null;
  paused = false;
  play() { this.onplay?.(); return Promise.resolve(); }
  pause() { this.paused = true; }
  removeAttribute(_name: string) {}
  load() {}
  end() { this.onended?.(); }
}

const wait = (ms = 5) => new Promise((resolve) => setTimeout(resolve, ms));
function recognitionTarget(fake: FakeRecognition): Window {
  return { SpeechRecognition: function () { return fake; } } as unknown as Window;
}

function createIntegratedVoiceHarness() {
  const recognition = new FakeRecognition();
  const audios: FakeAudio[] = [];
  const synthesisTexts: string[] = [];
  const metadata: Array<{ segment_index?: number; segment_start_ms?: number; visemes: Array<{ at_ms: number }> }> = [];
  const states: string[] = [];
  let vadCallbacks: VoiceActivityCallbacks | undefined;
  let interrupted = 0;
  let submitted: string[] = [];
  const runtime: SpeechOutputRuntime = {
    synthesize: async (_characterId, text, _locale, _signal) => {
      synthesisTexts.push(text);
      return {
        character_id: 7,
        audio_id: "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
        audio_url: "/api/v1/character-studio/audio/aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa.wav",
        engine: "piper",
        language: "hi-IN",
        duration_ms: 500,
        visemes: [{ at_ms: 25, duration_ms: 80, viseme: "aa" }],
        alignment_mode: "forced",
        warning: null,
        browser_speech_fallback: false,
      };
    },
    fetchAudio: async () => new Blob(["wav"]),
    createAudio: () => {
      const audio = new FakeAudio();
      audios.push(audio);
      return audio as unknown as HTMLAudioElement;
    },
    createObjectURL: () => "blob:ws07-integration",
    revokeObjectURL: () => {},
    speakBrowser: () => ({ stop() {} }),
  };
  const output = createCharacterSpeechOutput(7, runtime);
  const controller = new VoiceConversationController({
    locale: "hi-IN",
    enableNeuralVAD: true,
    recognitionTarget: recognitionTarget(recognition),
    speechEndDebounceMs: 1,
    voiceActivityFactory: async (callbacks) => {
      vadCallbacks = callbacks;
      return { stop() {}, get active() { return true; } };
    },
    submitUserText: async (text) => {
      submitted.push(text);
      return "यह एक लंबा उत्तर है। ".repeat(35);
    },
    speak: (text, locale, callbacks: SpeechOutputCallbacks) => output.speak(text, locale, {
      ...callbacks,
      onMetadata: (item) => {
        metadata.push({
          segment_index: item.segment_index,
          segment_start_ms: item.segment_start_ms,
          visemes: item.visemes,
        });
        callbacks.onMetadata?.(item);
      },
    }),
    callbacks: {
      onStateChange: (state) => states.push(state),
      onInterrupted: () => { interrupted += 1; },
    },
  });
  return { recognition, audios, synthesisTexts, metadata, states, controller, getVad: () => vadCallbacks, getSubmitted: () => submitted, getInterrupted: () => interrupted };
}

async function submitConfirmedTranscript(harness: ReturnType<typeof createIntegratedVoiceHarness>) {
  harness.controller.start();
  await wait();
  harness.recognition.speechStart();
  harness.recognition.result("कृपया इस उत्तर को समझाइए");
  harness.recognition.speechEnd();
  await wait();
  expect(harness.controller.currentState).toBe("awaiting_confirmation");
  expect(await harness.controller.confirmTranscript("कृपया इस उत्तर को सरल भाषा में समझाइए")).toBe(true);
  await wait();
}

test.describe("WS-07 Chat 04 streaming voice integration", () => {
  test("confirmed Hindi transcript flows through controller into chunked WAV playback and cumulative visemes", async () => {
    const harness = createIntegratedVoiceHarness();
    await submitConfirmedTranscript(harness);

    expect(harness.getSubmitted()).toEqual(["कृपया इस उत्तर को सरल भाषा में समझाइए"]);
    expect(harness.synthesisTexts).toHaveLength(1);
    expect(harness.audios).toHaveLength(1);
    expect(harness.metadata[0].segment_index).toBe(0);
    expect(harness.metadata[0].segment_start_ms).toBe(0);
    expect(harness.metadata[0].visemes[0].at_ms).toBe(25);

    harness.audios[0].onplay?.();
    expect(harness.controller.currentState).toBe("speaking");

    let completedSegments = 0;
    while (completedSegments < 20) {
      const current = harness.audios[completedSegments];
      if (!current) break;
      current.end();
      completedSegments += 1;
      await wait();
      if (harness.controller.currentState === "listening") break;
    }

    expect(harness.synthesisTexts.length).toBeGreaterThan(1);
    expect(harness.metadata.map((item) => item.segment_index)).toEqual(
      harness.metadata.map((_item, index) => index),
    );
    expect(harness.metadata.slice(1).every((item) => (item.segment_start_ms ?? 0) > 0)).toBe(true);
    expect(harness.controller.currentState).toBe("listening");
    harness.controller.stop();
  });

  test("neural VAD barge-in interrupts active chunk playback and prevents later segments", async () => {
    const harness = createIntegratedVoiceHarness();
    await submitConfirmedTranscript(harness);
    expect(harness.getVad()).toBeDefined();
    expect(harness.audios).toHaveLength(1);

    harness.audios[0].onplay?.();
    expect(harness.controller.currentState).toBe("speaking");
    harness.getVad()?.onSpeechStart?.();

    expect(harness.getInterrupted()).toBe(1);
    expect(harness.audios[0].paused).toBe(true);
    expect(harness.controller.currentState).toBe("transcribing");

    harness.audios[0].end();
    await wait();
    expect(harness.synthesisTexts).toHaveLength(1);
    harness.controller.stop();
  });
});
