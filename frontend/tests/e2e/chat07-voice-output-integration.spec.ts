import { expect, test } from "@playwright/test";
import { VoiceConversationController } from "../../src/chat04/voiceConversation";
import { createCharacterSpeechOutput } from "../../src/chat04/speechOutput";

class FakeRecognition {
  lang = "";
  continuous = false;
  interimResults = false;
  maxAlternatives = 1;
  onstart: (() => void) | null = null;
  onspeechstart: (() => void) | null = null;
  onspeechend: (() => void) | null = null;
  onresult: ((event: any) => void) | null = null;
  onerror: ((event: any) => void) | null = null;
  onend: (() => void) | null = null;

  start() { this.onstart?.(); }
  stop() { this.onend?.(); }
  abort() { this.onend?.(); }
  submitFinal(text: string) {
    this.onspeechstart?.();
    this.onresult?.({
      resultIndex: 0,
      results: [{ isFinal: true, 0: { transcript: text } }],
    });
    this.onspeechend?.();
  }
}

const wait = (ms = 10) => new Promise((resolve) => setTimeout(resolve, ms));

test("voice controller connects confirmed speech to Character Studio output adapter", async () => {
  const recognition = new FakeRecognition();
  const submitted: string[] = [];
  const spoken: string[] = [];
  const stopped: string[] = [];
  const metadata: string[] = [];
  const target = {
    SpeechRecognition: function () { return recognition; },
  } as unknown as Window;

  const output = createCharacterSpeechOutput(7, {
    synthesize: async (_characterId, text, locale, signal) => {
      expect(signal.aborted).toBe(false);
      return {
        character_id: 7,
        audio_id: null,
        audio_url: null,
        engine: "browser-fallback",
        language: locale,
        duration_ms: 0,
        visemes: [],
        alignment_mode: "none",
        warning: "Local speech engine unavailable",
        browser_speech_fallback: true,
      };
    },
    fetchAudio: async () => new Blob(),
    createAudio: () => { throw new Error("browser fallback should not create an audio element"); },
    createObjectURL: () => "blob:unused",
    revokeObjectURL: () => undefined,
    speakBrowser: (text, locale, callbacks) => {
      spoken.push(`${locale}:${text}`);
      callbacks.onStart?.();
      return { stop: () => stopped.push(text) };
    },
  });

  const controller = new VoiceConversationController({
    locale: "hi-IN",
    recognitionTarget: target,
    speechEndDebounceMs: 1,
    submitUserText: async (text) => {
      submitted.push(text);
      return "यह आपका उत्तर है।";
    },
    speak: (text, locale, callbacks) => output.speak(text, locale, callbacks),
    callbacks: {
      onSpeechMetadata: (value) => metadata.push(value.engine),
    },
  });

  expect(controller.start()).toBe(true);
  recognition.submitFinal("मुझे मौसम बताओ");
  await wait();
  expect(controller.currentState).toBe("awaiting_confirmation");
  expect(submitted).toEqual([]);

  expect(await controller.confirmTranscript("आज का मौसम बताओ")).toBe(true);
  await wait();

  expect(submitted).toEqual(["आज का मौसम बताओ"]);
  expect(spoken).toEqual(["hi-IN:यह आपका उत्तर है।"]);
  expect(metadata).toEqual(["browser-fallback"]);
  expect(controller.currentState).toBe("speaking");

  controller.stop();
  expect(stopped).toEqual(["यह आपका उत्तर है।"]);
});
