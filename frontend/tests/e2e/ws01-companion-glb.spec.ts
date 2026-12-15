import { test, expect } from "@playwright/test";

test("generated Blender GLB loads in the existing Three.js Character Studio viewer", async ({ page }, testInfo) => {
  test.setTimeout(120_000);
  const character = {
    id: 71,
    title: "Mira",
    name: "Mira",
    description: "A friendly AI tutor.",
    style: "anime",
    personality: "friendly_tutor",
    language: "en-IN",
    voice: { engine: "auto", voice_id: "", speed: 1, pitch: 1 },
    version: 1,
    outfit: "futuristic professional outfit",
    hair: "midnight blue",
    eyes: "blue",
    reference_assets: [],
    portrait_url: "/api/v1/character-studio/characters/71/portrait.svg",
  };

  await page.route("**/api/v1/**", async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    let body: any = [];
    if (path === "/api/v1/character-studio/characters" && request.method() === "GET") body = [character];
    else if (path === "/api/v1/character-studio/projects") body = [];
    else if (path === "/api/v1/character-studio/capabilities") body = { blender: true, ffmpeg: false, piper: false, espeak: false, mfa: false };
    else if (path === "/api/v1/character-studio/characters/71/versions") body = [];
    else if (path === "/api/v1/character-studio/characters/71/export/glb" && request.method() === "POST") {
      body = { glb_url: "/test-assets/companion.glb" };
    }
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(body) });
  });

  await page.goto("/#/character-studio");
  await expect(page.getByRole("heading", { name: /Speak with the selected character/i })).toBeVisible();

  await page.getByRole("button", { name: /Export 3D GLB/i }).click();
  await expect(page.getByText("Character exported to GLB and loaded into the 3D companion preview.")).toBeVisible();
  const viewer = page.locator(".avatar-stage");
  await expect(viewer).toHaveAttribute("data-webgl-available", /^(true|false)$/);
  if (testInfo.project.name === "chromium-swiftshader") {
    await expect(viewer).toHaveAttribute("data-webgl-available", "true");
  }
  await expect(viewer).toHaveAttribute("data-model-loaded", "true", { timeout: 15_000 });
  await expect(viewer).toHaveAttribute("data-holographic", await viewer.getAttribute("data-webgl-available") === "true" ? "true" : "false");
  await expect(viewer).toHaveAttribute("data-holographic-intensity", "0.18");
  await expect.poll(async () => Number(await viewer.getAttribute("data-holographic-materials"))).toBeGreaterThan(0);
  await expect.poll(() => viewer.getAttribute("data-model-animations")).toContain("Companion_Idle");
  await expect.poll(() => viewer.getAttribute("data-model-animations")).toContain("Companion_Talk_Demo");
  await expect.poll(() => viewer.getAttribute("data-model-animations")).toContain("Companion_Wave");
  await expect.poll(() => viewer.getAttribute("data-model-animations")).toContain("Companion_Present");
  await expect.poll(() => viewer.getAttribute("data-model-animations")).toContain("Companion_Point");
  await expect.poll(() => viewer.getAttribute("data-model-animations")).toContain("Companion_Think");
  await expect.poll(() => viewer.getAttribute("data-model-morph-targets")).toContain("viseme_aa");
  await expect.poll(() => viewer.getAttribute("data-model-morph-targets")).toContain("viseme_ee");
  await expect.poll(() => viewer.getAttribute("data-model-morph-targets")).toContain("viseme_oh");
  await expect.poll(() => viewer.getAttribute("data-model-morph-targets")).toContain("viseme_fv");
  await expect.poll(() => viewer.getAttribute("data-model-morph-targets")).toContain("viseme_mbp");
  await expect.poll(() => viewer.getAttribute("data-model-morph-targets")).toContain("viseme_rest");
  await expect(viewer).toHaveAttribute("data-active-viseme", "rest");
  await expect(viewer).toHaveAttribute("data-viseme-cue-count", "0");
  for (const expression of ["smile", "happy", "sad", "angry", "surprised", "thinking", "blink"]) {
    await expect.poll(() => viewer.getAttribute("data-model-morph-targets")).toContain(expression);
  }
  // The browser-side SkinnedMesh count is the runtime proof; node metadata is validated in the GLB build job.
  await expect.poll(async () => Number(await viewer.getAttribute("data-model-skinned-meshes"))).toBeGreaterThan(0);
  for (const gesture of ["wave", "presenting", "point", "thinking", "talk"]) {
    await page.evaluate(name => window.dispatchEvent(new CustomEvent("companion-speak", { detail: { text: "Hello", gesture: name } })), gesture);
    await expect(viewer).toHaveAttribute("data-last-animation", gesture);
    await expect.poll(async () => Number(await viewer.getAttribute("data-last-animation-time"))).toBeGreaterThan(0);
  }
  await page.evaluate(() => window.dispatchEvent(new CustomEvent("companion:state.v1", { detail: {
    version: 1, event_id: "ws01-state-acceptance-1", occurred_at: new Date().toISOString(),
    source: "intelligence", task_id: "task-ws01-acceptance", sequence: 1, status_version: 1, state: "planning", emotion: "thinking", gesture: "think"
  } })));
  await expect(viewer).toHaveAttribute("data-companion-state", "planning");
  await expect(viewer).toHaveAttribute("data-holographic-intensity", "0.68");
  await expect(viewer).toHaveAttribute("data-companion-task-id", "task-ws01-acceptance");
  await expect(viewer).toHaveAttribute("data-companion-task-sequence", "1");
  await expect(viewer).toHaveAttribute("data-companion-task-status-version", "1");
  await expect(viewer).toHaveAttribute("data-last-animation", "think");
  await expect(viewer).toHaveAttribute("data-active-expression", "thinking");
  for (const [index, emotion] of ["happy", "sad", "angry", "surprised", "thinking", "friendly"].entries()) {
    await page.evaluate(({ sequence, emotion }) => window.dispatchEvent(new CustomEvent("companion:state.v1", { detail: {
      version: 1, event_id: `ws01-expression-${emotion}`, occurred_at: new Date().toISOString(),
      source: "intelligence", task_id: "task-ws01-acceptance", sequence, status_version: sequence,
      state: "planning", emotion
    } })), { sequence: index + 2, emotion });
    await expect(viewer).toHaveAttribute("data-active-expression", emotion);
  }
  // Intelligence cannot publish unscoped state that overwrites an active task projection.
  await page.evaluate(() => window.dispatchEvent(new CustomEvent("companion:state.v1", { detail: {
    version: 1, event_id: "ws01-state-unscoped-intelligence", occurred_at: new Date().toISOString(),
    source: "intelligence", state: "idle"
  } })));
  await expect(viewer).toHaveAttribute("data-companion-state", "planning");
  // The interrupt is only a playback command; it must not change the task-state projection.
  await page.evaluate(() => window.dispatchEvent(new CustomEvent("companion:speech.v1", { detail: {
    version: 1, event_id: "ws01-speech-acceptance-1", occurred_at: new Date().toISOString(),
    correlation_id: "ws01-speech-correlation", text: "Hello", language: "en-IN",
    cue_source: "estimated_grapheme", visemes: [{ at_ms: 0, duration_ms: 120, viseme: "aa" }]
  } })));
  await expect(viewer).toHaveAttribute("data-last-speech-cue-source", "estimated_grapheme");
  await expect(viewer).toHaveAttribute("data-companion-correlation-id", "ws01-speech-correlation");
  await page.evaluate(() => window.dispatchEvent(new CustomEvent("companion:interrupt.v1", { detail: {
    version: 1, event_id: "ws01-interrupt-acceptance-1", occurred_at: new Date().toISOString(),
    correlation_id: "ws01-speech-correlation", reason: "acceptance-test"
  } })));
  await expect(viewer).toHaveAttribute("data-last-interrupt-event-id", "ws01-interrupt-acceptance-1");
  await expect(viewer).toHaveAttribute("data-companion-state", "planning");
  // Invalid versions and duplicate event IDs are ignored at the renderer boundary.
  await page.evaluate(() => window.dispatchEvent(new CustomEvent("companion:state.v1", { detail: {
    version: 2, event_id: "ws01-invalid-version", occurred_at: new Date().toISOString(),
    source: "intelligence", state: "error"
  } })));
  await expect(viewer).toHaveAttribute("data-companion-state", "planning");
  await page.evaluate(() => window.dispatchEvent(new CustomEvent("companion:state.v1", { detail: {
    version: 1, event_id: "ws01-state-stale-acceptance", occurred_at: new Date().toISOString(),
    source: "intelligence", task_id: "task-ws01-acceptance", sequence: 1, status_version: 1, state: "error"
  } })));
  await expect(viewer).toHaveAttribute("data-companion-state", "planning");
  const reconcileRequest = await page.evaluate(() => new Promise<any>(resolve => {
    const listener = (event: Event) => {
      window.removeEventListener("companion:state.reconcile.v1", listener);
      resolve((event as CustomEvent).detail);
    };
    window.addEventListener("companion:state.reconcile.v1", listener);
    window.dispatchEvent(new CustomEvent("companion:state.v1", { detail: {
      version: 1, event_id: "ws01-state-gap-acceptance", occurred_at: new Date().toISOString(),
      source: "intelligence", task_id: "task-ws01-acceptance", sequence: 9, status_version: 8, state: "working"
    } }));
  }));
  expect(reconcileRequest.task_id).toBe("task-ws01-acceptance");
  expect(reconcileRequest.after_sequence).toBe(7);
  expect(reconcileRequest.requested_sequence).toBe(9);
  expect(reconcileRequest.request_id).toBeTruthy();
  await expect(viewer).toHaveAttribute("data-state-projection", "stale-gap");
  await expect(viewer).toHaveAttribute("data-companion-state", "planning");
  // The state owner answers the explicit reconciliation request with a matching checkpoint.
  await page.evaluate(requestId => window.dispatchEvent(new CustomEvent("companion:state.snapshot.v1", { detail: {
    version: 1, event_id: "ws01-state-snapshot-acceptance", occurred_at: new Date().toISOString(),
    source: "intelligence", task_id: "task-ws01-acceptance", sequence: 9, status_version: 8,
    state: "speaking", request_id: requestId
  } })), reconcileRequest.request_id);
  await expect(viewer).toHaveAttribute("data-state-projection", "reconciled");
  await expect(viewer).toHaveAttribute("data-companion-state", "speaking");
  await expect(viewer).toHaveAttribute("data-companion-task-sequence", "9");
  // A late replay from a previously active task must not roll the avatar backwards.
  await page.evaluate(() => window.dispatchEvent(new CustomEvent("companion:state.v1", { detail: {
    version: 1, event_id: "ws01-state-other-task", occurred_at: new Date().toISOString(),
    source: "intelligence", task_id: "task-ws01-other", sequence: 1, status_version: 1, state: "working"
  } })));
  await expect(viewer).toHaveAttribute("data-companion-state", "working");
  await page.evaluate(() => window.dispatchEvent(new CustomEvent("companion:state.v1", { detail: {
    version: 1, event_id: "ws01-state-old-task-replay", occurred_at: new Date().toISOString(),
    source: "intelligence", task_id: "task-ws01-acceptance", sequence: 1, status_version: 1, state: "error"
  } })));
  await expect(viewer).toHaveAttribute("data-companion-state", "working");
  await page.evaluate(() => window.dispatchEvent(new CustomEvent("companion:state.v1", { detail: {
    version: 1, event_id: "ws01-state-other-task-next", occurred_at: new Date().toISOString(),
    source: "intelligence", task_id: "task-ws01-other", sequence: 2, status_version: 2, state: "planning"
  } })));
  await expect(viewer).toHaveAttribute("data-companion-state", "planning");
  await page.evaluate(() => window.dispatchEvent(new CustomEvent("companion:state.v1", { detail: {
    version: 1, event_id: "ws01-state-invalid-timestamp", occurred_at: "2026-12-15T10:00:00+05:30",
    source: "intelligence", task_id: "task-ws01-other", sequence: 3, status_version: 3, state: "error"
  } })));
  await expect(viewer).toHaveAttribute("data-companion-state", "planning");
  await page.evaluate(() => window.dispatchEvent(new CustomEvent("companion-speak", { detail: {
    text: "Legacy voice provenance", cueSource: "montreal-forced-aligner"
  } })));
  await expect(viewer).toHaveAttribute("data-last-speech-cue-source", "forced_alignment");
  await page.evaluate(() => window.dispatchEvent(new CustomEvent("companion:speech.v1", { detail: {
    version: 1, event_id: "ws01-speech-untrusted-url", occurred_at: new Date().toISOString(),
    correlation_id: "ws01-untrusted-correlation", text: "Fallback text", language: "en-IN",
    cue_source: "estimated_grapheme", audio_url: "https://untrusted.example/audio.mp3",
    visemes: [{ at_ms: 0, duration_ms: 120, viseme: "aa" }]
  } })));
  await expect(viewer).toHaveAttribute("data-audio-playback", "degraded");
  await expect(viewer).toHaveAttribute("data-companion-state", "planning");
  // A same-origin audio URL that fails to load must set degraded diagnostics and use text TTS fallback.
  const fallbackCountBeforePlaybackFailure = Number(await viewer.getAttribute("data-tts-fallback-count") || "0");
  await page.evaluate(() => {
    const stage = document.querySelector(".avatar-stage") as HTMLElement;
    stage.dataset.audioPlayback = "starting";
    window.dispatchEvent(new CustomEvent("companion:speech.v1", { detail: {
      version: 1, event_id: "ws01-speech-playback-failure", occurred_at: new Date().toISOString(),
      correlation_id: "ws01-failure-correlation", text: "Read this fallback", language: "en-IN",
      cue_source: "estimated_phoneme", audio_url: "/test-assets/nonexistent-audio.mp3",
      visemes: [{ at_ms: 0, duration_ms: 120, viseme: "aa" }]
    } }));
  });
  await expect(viewer).toHaveAttribute("data-audio-playback", "degraded");
  await expect.poll(async () => Number(await viewer.getAttribute("data-tts-fallback-count"))).toBeGreaterThan(fallbackCountBeforePlaybackFailure);
  await expect(viewer).toHaveAttribute("data-companion-state", "planning");
  await page.emulateMedia({ reducedMotion: "reduce" });
  await expect(viewer).toHaveAttribute("data-reduced-motion", "true");
  await page.evaluate(() => window.dispatchEvent(new CustomEvent("companion-speak", { detail: { text: "Hello", gesture: "wave" } })));
  await expect(viewer).toHaveAttribute("data-active-animation", "idle");
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await expect(viewer).toHaveAttribute("data-reduced-motion", "false");
  await page.evaluate(() => window.dispatchEvent(new Event("companion-interrupt")));
  await expect(viewer).toHaveAttribute("data-active-animation", "idle");

  // The WS-01 renderer consumes Chat 05's existing semantic capability-card DOM contract.
  // No capability-card component, catalogue, navigation or execution code is duplicated here.
  await page.evaluate(() => window.dispatchEvent(new CustomEvent("companion:state.v1", { detail: {
    version: 1, event_id: "ws01-card-idle", occurred_at: new Date().toISOString(),
    source: "intelligence", task_id: "task-ws01-card-interaction", sequence: 1, status_version: 1, state: "idle"
  } })));
  await expect(viewer).toHaveAttribute("data-companion-state", "idle");
  if (testInfo.project.name === "chromium-swiftshader") {
    await page.evaluate(() => {
      const explorer = document.createElement("section");
      explorer.className = "cos-capability-explorer";
      explorer.setAttribute("aria-label", "Capability explorer acceptance fixture");
      const card = document.createElement("article");
      card.className = "cos-capability-card";
      card.dataset.capabilityId = "capability.calendar";
      card.dataset.availability = "available";
      const button = document.createElement("button");
      button.className = "cos-capability-card__action";
      button.type = "button";
      button.setAttribute("aria-label", "Open Calendar capability");
      button.textContent = "Explore capability";
      card.append(button);
      const unavailable = document.createElement("article");
      unavailable.className = "cos-capability-card";
      unavailable.dataset.capabilityId = "capability.unavailable";
      unavailable.dataset.availability = "unavailable";
      unavailable.textContent = "Unavailable capability";
      explorer.append(card, unavailable);
      document.body.append(explorer);
    });
    const card = page.locator('.cos-capability-card[data-capability-id="capability.calendar"]');
    const action = card.locator("button.cos-capability-card__action");
    await card.hover();
    await expect(viewer).toHaveAttribute("data-card-interaction", "hover");
    await expect(viewer).toHaveAttribute("data-card-capability-id", "capability.calendar");
    await expect(viewer).toHaveAttribute("data-active-animation", "point");
    await expect(viewer).toHaveAttribute("data-active-expression", "curious");
    await expect(viewer).toHaveAttribute("data-holographic-intensity", "0.30");

    await action.focus();
    await expect(viewer).toHaveAttribute("data-card-interaction", "focus");
    await expect(viewer).toHaveAttribute("data-active-animation", "point");
    await action.click();
    await expect(viewer).toHaveAttribute("data-card-interaction", "selected");
    await expect(viewer).toHaveAttribute("data-active-animation", "presenting");
    await expect(viewer).toHaveAttribute("data-active-expression", "happy");
    await expect(viewer).toHaveAttribute("data-holographic-intensity", "0.38");
    await expect(viewer).toHaveAttribute("data-card-interaction", "focus", { timeout: 3_000 });

    await action.evaluate((button: HTMLButtonElement) => button.blur());
    await page.mouse.move(5, 5);
    await expect(viewer).not.toHaveAttribute("data-card-interaction", /.+/);
    await expect(viewer).not.toHaveAttribute("data-card-capability-id", /.+/);
    await expect(viewer).toHaveAttribute("data-holographic-intensity", "0.18");

    const unavailable = page.locator('.cos-capability-card[data-capability-id="capability.unavailable"]');
    await unavailable.hover();
    await expect(viewer).not.toHaveAttribute("data-card-interaction", /.+/);

    await card.hover();
    await expect(viewer).toHaveAttribute("data-card-interaction", "hover");
    await page.evaluate(() => window.dispatchEvent(new CustomEvent("companion:state.v1", { detail: {
      version: 1, event_id: "ws01-card-state-priority", occurred_at: new Date().toISOString(),
      source: "intelligence", task_id: "task-ws01-card-interaction", sequence: 2, status_version: 2, state: "working"
    } })));
    await expect(viewer).toHaveAttribute("data-companion-state", "working");
    await expect(viewer).not.toHaveAttribute("data-card-interaction", /.+/);
    await expect(viewer).toHaveAttribute("data-holographic-intensity", "0.82");
    await page.mouse.move(5, 5);
    await card.hover();
    await expect(viewer).not.toHaveAttribute("data-card-interaction", /.+/);
    await expect(viewer).toHaveAttribute("data-active-animation", "think");
    await page.evaluate(() => document.querySelector(".cos-capability-explorer")?.remove());
  }

  // Replace the GLB repeatedly through the same event boundary used by Character Studio.
  const replacementAsset = await page.evaluate(async () => {
    const response = await fetch("/test-assets/companion.glb");
    if (!response.ok) throw new Error("Could not fetch generated GLB fixture for replacement test");
    return Array.from(new Uint8Array(await response.arrayBuffer()));
  });
  if (testInfo.project.name === "chromium-swiftshader") {
    await page.evaluate(() => new Promise<void>(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve()))));
  }
  const baselineGeometryCount = testInfo.project.name === "chromium-swiftshader"
    ? Number(await viewer.getAttribute("data-renderer-geometries")) : 0;
  const baselineTextureCount = testInfo.project.name === "chromium-swiftshader"
    ? Number(await viewer.getAttribute("data-renderer-textures")) : 0;
  for (let i = 0; i < 3; i++) {
    await page.evaluate(bytes => {
      const file = new File([new Uint8Array(bytes)], "replacement.glb", { type: "model/gltf-binary" });
      window.dispatchEvent(new CustomEvent("companion-load-model", { detail: file }));
    }, replacementAsset);
    await expect(viewer).toHaveAttribute("data-model-loaded", "true");
  }
  await expect(viewer).toHaveAttribute("data-model-installed-request-id", "4");
  // Dispatch two replacements together; only the newest request may become the installed model.
  await page.evaluate(bytes => {
    for (let i = 0; i < 2; i++) {
      const file = new File([new Uint8Array(bytes)], `racing-replacement-${i}.glb`, { type: "model/gltf-binary" });
      window.dispatchEvent(new CustomEvent("companion-load-model", { detail: file }));
    }
  }, replacementAsset);
  await expect(viewer).toHaveAttribute("data-model-installed-request-id", "6");
  await expect(viewer).toHaveAttribute("data-pending-model-count", "0");
  if (testInfo.project.name === "chromium-swiftshader") {
    await page.evaluate(() => new Promise<void>(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve()))));
    const geometryCount = Number(await viewer.getAttribute("data-renderer-geometries"));
    const textureCount = Number(await viewer.getAttribute("data-renderer-textures"));
    expect(geometryCount).toBeGreaterThan(0);
    expect(textureCount).toBeGreaterThanOrEqual(0);
    expect(geometryCount).toBe(baselineGeometryCount);
    expect(textureCount).toBe(baselineTextureCount);
  }
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(viewer).toBeVisible();
  const mobileBounds = await viewer.boundingBox();
  expect(mobileBounds).not.toBeNull();
  expect(mobileBounds!.width).toBeGreaterThan(0);
  expect(mobileBounds!.width).toBeLessThanOrEqual(390);
  await page.screenshot({ path: `test-results/ws01-companion-glb-${testInfo.project.name}.png`, fullPage: true });
});
