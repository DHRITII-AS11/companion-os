import { ApiError } from "../../src/api";
import { expect, test } from "@playwright/test";
import {
  createCharacterSpeechOutput,
  type SpeechOutputRuntime,
} from "../../src/chat04/speechOutput";

const metadata = {
  engine: "piper",
  language: "hi-IN",
  duration_ms: 900,
  visemes: [{ at_ms: 0, duration_ms: 100, viseme: "aa" as const }],
  alignment_mode: "phonemizer-estimated",
  warning: null,
  browser_speech_fallback: false,
};

class FakeAudio {
  onplay: (() => void) | null = null;
  onended: (() => void) | null = null;
  onerror: (() => void) | null = null;
  paused = false;
  removed = false;
  loaded = false;
  play() { this.onplay?.(); return Promise.resolve(); }
  pause() { this.paused = true; }
  removeAttribute(name: string) { if (name === "src") this.removed = true; }
  load() { this.loaded = true; }
  end() { this.onended?.(); }
  fail() { this.onerror?.(); }
}
function runtime(overrides: Partial<SpeechOutputRuntime> = {}) {
  const audio = new FakeAudio();
  const calls = { synthesize: 0, fetch: 0, browser: 0, revoked: 0, signal: undefined as AbortSignal | undefined };
  const base: SpeechOutputRuntime = {
    synthesize: async (_id, _text, _locale, signal) => { calls.synthesize++; calls.signal = signal; return { character_id: 7, audio_id: "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", audio_url: "/api/v1/character-studio/audio/aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa.wav", ...metadata }; },
    fetchAudio: async (_path, signal) => { calls.fetch++; calls.signal = signal; return new Blob(["wav"]); },
    createAudio: () => audio as unknown as HTMLAudioElement,
    createObjectURL: () => "blob:voice-test",
    revokeObjectURL: () => { calls.revoked++; },
    speakBrowser: (_text, _locale, callbacks) => {
      calls.browser++;
      callbacks.onStart?.();
      return { stop() {} };
    },
  };
  return { audio, calls, runtime: { ...base, ...overrides } };
}
const wait = () => new Promise((resolve) => setTimeout(resolve, 0));

test.describe("Chat 04 Character Studio speech output adapter", () => {
  test("synthesizes through existing API, downloads protected WAV and plays local audio", async () => {
    const fixture = runtime();
    const events: string[] = [];
    const output = createCharacterSpeechOutput(7, fixture.runtime);
    const session = output.speak("नमस्ते Companion", "hi-IN", {
      onStart: () => events.push("start"),
      onEnd: () => events.push("end"),
      onMetadata: (value) => events.push(value.engine),
    });
    await wait();
    expect(fixture.calls.synthesize).toBe(1);
    expect(fixture.calls.fetch).toBe(1);
    expect(fixture.calls.browser).toBe(0);
    expect(events).toEqual(["piper", "start"]);
    fixture.audio.end();
    expect(events).toEqual(["piper", "start", "end"]);
    expect(fixture.calls.revoked).toBe(1);
    session.stop();
  });

  test("uses browser speech only when backend explicitly reports local fallback", async () => {
    const fixture = runtime({
      synthesize: async () => ({
        character_id: 7, audio_id: null, audio_url: null,
        ...metadata, engine: "browser", browser_speech_fallback: true,
        warning: "No local engine configured.",
      }),
    });
    const events: string[] = [];
    createCharacterSpeechOutput(7, fixture.runtime).speak("Hello", "en-IN", {
      onStart: () => events.push("start"),
      onFallback: () => events.push("fallback"),
    });
    await wait();
    expect(fixture.calls.fetch).toBe(0);
    expect(fixture.calls.browser).toBe(1);
    expect(events).toEqual(["fallback", "start"]);
  });

  test("does not bypass an authorization failure with browser speech", async () => {
    const fixture = runtime({
      synthesize: async () => { throw new ApiError("Forbidden", 403, "test-request"); },
    });
    const errors: unknown[] = [];
    createCharacterSpeechOutput(7, fixture.runtime).speak("Private response", "en-IN", {
      onError: (error) => errors.push(error),
    });
    await wait();
    expect(fixture.calls.browser).toBe(0);
    expect(errors).toHaveLength(1);
  });

  test("rejects an external audio URL and uses the browser fallback", async () => {
    const fixture = runtime({
      synthesize: async () => ({
        character_id: 7, audio_id: "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
        audio_url: "https://untrusted.example/audio.wav",
        ...metadata,
      }),
    });
    createCharacterSpeechOutput(7, fixture.runtime).speak("Safe fallback", "en-IN");
    await wait();
    expect(fixture.calls.fetch).toBe(0);
    expect(fixture.calls.browser).toBe(1);
  });

  test("stop aborts pending synthesis and prevents late playback", async () => {
    let resolveSynthesis: ((value: any) => void) | undefined;
    let fixtureSignal: AbortSignal | undefined;
    const fixture = runtime({
      synthesize: async (_id, _text, _locale, signal) => { fixtureSignal = signal; return new Promise((resolve) => { resolveSynthesis = resolve; }); },
    });
    const session = createCharacterSpeechOutput(7, fixture.runtime).speak("Cancel me", "en-IN");
    session.stop();
    resolveSynthesis?.({
      character_id: 7, audio_id: "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
      audio_url: "/api/v1/character-studio/audio/aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa.wav",
      ...metadata,
    });
    await wait();
    expect(fixtureSignal?.aborted).toBe(true);
    expect(fixture.calls.fetch).toBe(0);
    expect(fixture.calls.browser).toBe(0);
  });

  test("requires a valid Character Studio character ID", () => {
    expect(() => createCharacterSpeechOutput(0)).toThrow(/character ID/i);
  });
  test("falls back to browser synthesis when local playback is blocked", async () => {
    const blockedAudio = new FakeAudio();
    blockedAudio.play = () => Promise.reject(new Error("autoplay blocked"));
    const fixture = runtime({ createAudio: () => blockedAudio as unknown as HTMLAudioElement });
    const events: string[] = [];
    createCharacterSpeechOutput(7, fixture.runtime).speak("Fallback audio", "en-IN", {
      onFallback: () => events.push("fallback"),
    });
    await wait();
    expect(fixture.calls.browser).toBe(1);
    expect(events).toEqual(["fallback"]);
    expect(fixture.calls.revoked).toBe(1);
  });

  test("does not hide a protected WAV authorization failure", async () => {
    const fixture = runtime({
      fetchAudio: async () => { throw new ApiError("Forbidden audio asset", 403, "audio-request"); },
    });
    const errors: unknown[] = [];
    createCharacterSpeechOutput(7, fixture.runtime).speak("Private WAV", "en-IN", {
      onError: (error) => errors.push(error),
    });
    await wait();
    expect(fixture.calls.browser).toBe(0);
    expect(errors).toHaveLength(1);
  });

  test("rejects empty and overlong text before contacting the speech service", async () => {
    const fixture = runtime();
    const errors: unknown[] = [];
    const output = createCharacterSpeechOutput(7, fixture.runtime);
    output.speak("   ", "en-IN", { onError: (error) => errors.push(error) });
    output.speak("x".repeat(12_001), "en-IN", { onError: (error) => errors.push(error) });
    await wait();
    expect(fixture.calls.synthesize).toBe(0);
    expect(errors).toHaveLength(2);
  });

});
