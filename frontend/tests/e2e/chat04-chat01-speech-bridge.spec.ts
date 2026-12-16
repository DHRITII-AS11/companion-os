import { expect, test, type Page } from "@playwright/test";

const assistantReply = "This response is deliberately long enough to cross the speech chunk boundary. ".repeat(5);

function silentWav(durationMs = 900): Buffer {
  const sampleRate = 16_000;
  const dataSize = Math.round(sampleRate * durationMs / 1000) * 2;
  const wav = Buffer.alloc(44 + dataSize);
  wav.write("RIFF", 0);
  wav.writeUInt32LE(36 + dataSize, 4);
  wav.write("WAVE", 8);
  wav.write("fmt ", 12);
  wav.writeUInt32LE(16, 16);
  wav.writeUInt16LE(1, 20);
  wav.writeUInt16LE(1, 22);
  wav.writeUInt32LE(sampleRate, 24);
  wav.writeUInt32LE(sampleRate * 2, 28);
  wav.writeUInt16LE(2, 32);
  wav.writeUInt16LE(16, 34);
  wav.write("data", 36);
  wav.writeUInt32LE(dataSize, 40);
  return wav;
}

async function installVoiceFixtures(page: Page) {
  const captured = { taskBody: null as any, idempotencyKey: "", speechSegments: [] as string[] };

  await page.addInitScript(() => {
    localStorage.setItem("companion_api_token", "test-principal-token");
    (window as any).__playedSpeechAudio = [];
    (window as any).__fakeRecognition = null;
    (window as any).__vadOptions = null;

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
      start() { (window as any).__fakeRecognition = this; this.onstart?.(); }
      stop() { this.onend?.(); }
      abort() { this.onend?.(); }
    }
    (window as any).SpeechRecognition = FakeRecognition;
    (window as any).webkitSpeechRecognition = FakeRecognition;

    HTMLAudioElement.prototype.play = function () {
      const audio = this as HTMLAudioElement & { __testPaused?: boolean; __playTimer?: number; __playStartedAt?: number; __playCount?: number };
      audio.__testPaused = false;
      audio.__playCount = (audio.__playCount || 0) + 1;
      audio.__playStartedAt = performance.now();
      Object.defineProperty(audio, "paused", { configurable: true, get: () => Boolean(audio.__testPaused) });
      Object.defineProperty(audio, "currentTime", {
        configurable: true,
        get: () => Math.min(0.9, Math.max(0, (performance.now() - (audio.__playStartedAt || performance.now())) / 1000)),
      });
      (window as any).__playedSpeechAudio.push(audio);
      audio.dispatchEvent(new Event("play"));
      audio.__playTimer = window.setTimeout(() => {
        if (!audio.__testPaused) audio.onended?.(new Event("ended") as any);
      }, 900);
      return Promise.resolve();
    };
    HTMLAudioElement.prototype.pause = function () {
      const audio = this as HTMLAudioElement & { __testPaused?: boolean; __playTimer?: number };
      audio.__testPaused = true;
      if (audio.__playTimer) window.clearTimeout(audio.__playTimer);
    };
    HTMLAudioElement.prototype.load = function () {};
  });

  await page.route("https://cdn.jsdelivr.net/npm/onnxruntime-web@1.22.0/dist/ort.wasm.min.js", route =>
    route.fulfill({ status: 200, contentType: "application/javascript", body: "window.ort={};" }));
  await page.route("https://cdn.jsdelivr.net/npm/@ricky0123/vad-web@0.0.31/dist/bundle.min.js", route =>
    route.fulfill({
      status: 200,
      contentType: "application/javascript",
      body: "window.vad={MicVAD:{new:async(options)=>{window.__vadOptions=options;return {start(){},pause(){}};}}};",
    }));

  await page.route("**/api/v1/**", async route => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    const method = request.method();
    const json = (body: unknown, status = 200) => route.fulfill({
      status, contentType: "application/json", body: JSON.stringify(body),
    });

    if (path === "/api/v1/auth/me") return json({ user_id: "principal-1", handle: "voice-test", display_name: "Voice Test" });
    if (path === "/api/v1/analytics") return json({});
    if (path === "/api/v1/implementation") return json([]);
    if (path === "/api/v1/character-studio/characters" && method === "GET") {
      return json([{ id: 7, name: "Mira", title: "Mira", description: "A voice-enabled tutor.", style: "anime", personality: "friendly_tutor", language: "en-IN", portrait_url: "/api/v1/character-studio/characters/7/portrait", version: 1, outfit: "lavender", hair: "blue", eyes: "violet", reference_assets: [] }]);
    }
    if (path === "/api/v1/character-studio/projects" && method === "GET") return json([]);
    if (path === "/api/v1/character-studio/capabilities") return json({});
    if (path.endsWith("/versions")) return json([]);
    if (path === "/api/v1/landing/conversations" && method === "POST") {
      return json({ data: { conversation_id: "conversation-voice-1" }, meta: { api_version: "1.0" } });
    }
    if (path === "/api/v1/landing/conversations/conversation-voice-1/tasks" && method === "POST") {
      captured.taskBody = request.postDataJSON();
      captured.idempotencyKey = request.headers()["idempotency-key"] || "";
      return json({ data: { task: { task_id: "task-voice-1", status: "accepted" } }, meta: { api_version: "1.0" } });
    }
    if (path === "/api/v1/landing/tasks/task-voice-1" && method === "GET") {
      return json({ data: { task: { task_id: "task-voice-1", status: "completed" } }, meta: { api_version: "1.0" } });
    }
    if (path === "/api/v1/landing/conversations/conversation-voice-1" && method === "GET") {
      return json({ data: { conversation_id: "conversation-voice-1", messages: [
        { role: "user", content: "Explain how a shared audio clock works." },
        { role: "assistant", content: assistantReply },
      ] }, meta: { api_version: "1.0" } });
    }
    if (path === "/api/v1/character-studio/avatar/speak" && method === "POST") {
      const body = request.postDataJSON();
      captured.speechSegments.push(body.text);
      return json({
        character_id: 7,
        audio_id: "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
        audio_url: "/api/v1/character-studio/audio/aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa.wav",
        engine: "piper",
        language: "en-IN",
        duration_ms: 900,
        visemes: [{ at_ms: 0, duration_ms: 300, viseme: "aa" }, { at_ms: 400, duration_ms: 250, viseme: "ee" }],
        alignment_mode: "phonemizer-estimated",
        warning: null,
        browser_speech_fallback: false,
      });
    }
    if (path.includes("/api/v1/character-studio/audio/")) {
      return route.fulfill({ status: 200, contentType: "audio/wav", body: silentWav() });
    }
    if (path.includes("/api/v1/character-studio/characters/7/portrait")) {
      return route.fulfill({ status: 200, contentType: "image/png", body: Buffer.from("iVBORw0KGgo=", "base64") });
    }
    if (path.startsWith("/api/v1/resources/")) return json([]);
    if (path === "/api/v1/landing/capabilities") return json({ data: { items: [] }, meta: { api_version: "1.0", request_id: "empty", served_at: "2026-12-16T00:00:00Z" } });
    return json({});
  });

  await page.goto("/app#/character-studio");
  await expect(page.locator("h1").filter({ hasText: "Character Studio" })).toBeVisible();
  await expect(page.getByTestId("character-voice-conversation")).toBeVisible();
  await expect(page.locator(".character-live-3d .avatar-stage")).toHaveAttribute("data-webgl-available", "true", { timeout: 7_000 });
  return captured;
}

async function startAndConfirmVoiceTurn(page: Page) {
  await page.getByRole("button", { name: "Start voice session" }).click();
  await expect.poll(() => page.evaluate(() => Boolean((window as any).__fakeRecognition))).toBe(true);
  await page.evaluate(() => {
    const recognition = (window as any).__fakeRecognition;
    recognition.onspeechstart?.();
    const result = Object.assign([{ transcript: "Explain how a shared audio clock works.", confidence: 0.96 }], { isFinal: true });
    recognition.onresult?.({ resultIndex: 0, results: [result] });
    recognition.onspeechend?.();
  });
  await expect(page.getByRole("textbox", { name: "Pending voice transcript" })).toBeVisible({ timeout: 5_000 });
  await page.getByRole("button", { name: "Confirm and submit task" }).click();
}

test.describe("Chat 04 voice controller ↔ Chat 01 renderer integration", () => {
  test("uses the same audio element for playback and avatar clock across cumulative chunks", async ({ page }) => {
    const captured = await installVoiceFixtures(page);
    await startAndConfirmVoiceTurn(page);

    const stage = page.locator(".character-live-3d .avatar-stage");
    await expect(stage).toHaveAttribute("data-speech-playback-owner", "chat04-output", { timeout: 10_000 });
    await expect(stage).toHaveAttribute("data-speech-segment-index", "1", { timeout: 10_000 });
    await expect(stage).toHaveAttribute("data-speech-segment-start-ms", "900");
    await expect(stage).toHaveAttribute("data-speech-state", "ended", { timeout: 10_000 });

    expect(captured.taskBody.message).toBe("Explain how a shared audio clock works.");
    expect(captured.taskBody.execution_preference).toBe("suggest_only");
    expect(captured.taskBody.client_context).toEqual({ surface: "character_studio_voice", character_id: "7" });
    expect(captured.idempotencyKey.length).toBeGreaterThanOrEqual(16);
    expect(captured.speechSegments.length).toBe(2);
    const playback = await page.evaluate(() => (window as any).__playedSpeechAudio.map((audio: any) => audio.__playCount));
    expect(playback).toEqual([1, 1]);
  });

  test("barge-in interrupts the controller-owned audio and renderer clock without starting the next chunk", async ({ page }) => {
    const captured = await installVoiceFixtures(page);
    await startAndConfirmVoiceTurn(page);
    const stage = page.locator(".character-live-3d .avatar-stage");
    await expect(stage).toHaveAttribute("data-speech-segment-index", "0", { timeout: 10_000 });
    await expect.poll(() => page.evaluate(() => Boolean((window as any).__vadOptions))).toBe(true);

    await page.evaluate(() => (window as any).__vadOptions.onSpeechRealStart());
    await expect(stage).toHaveAttribute("data-speech-state", "interrupted", { timeout: 5_000 });
    await expect.poll(() => page.evaluate(() => (window as any).__playedSpeechAudio.every((audio: any) => audio.paused))).toBe(true);
    await page.waitForTimeout(1_000);
    expect(captured.speechSegments.length).toBe(1);
    const playback = await page.evaluate(() => (window as any).__playedSpeechAudio.map((audio: any) => audio.__playCount));
    expect(playback).toEqual([1]);
  });

  test("unmounting Character Studio disposes the voice session and releases active playback", async ({ page }) => {
    await installVoiceFixtures(page);
    await startAndConfirmVoiceTurn(page);
    await expect(page.locator(".character-live-3d .avatar-stage")).toHaveAttribute("data-speech-segment-index", "0", { timeout: 10_000 });
    await page.getByRole("button", { name: "Overview" }).click();
    await expect(page.getByTestId("character-voice-conversation")).toHaveCount(0);
    await expect.poll(() => page.evaluate(() => (window as any).__playedSpeechAudio.every((audio: any) => audio.paused))).toBe(true);
  });
});
