import { test, expect } from "@playwright/test";

test("Character Studio creates an identity and exercises honest browser voice fallback", async ({ page }) => {
  const calls: string[] = [];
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
    reference_assets: [],
    portrait_url: "/api/v1/character-studio/characters/71/portrait.svg",
  };

  await page.route("**/api/v1/**", async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    calls.push(`${request.method()} ${path}`);
    let body: any = [];
    if (path === "/api/v1/character-studio/characters" && request.method() === "POST") body = character;
    else if (path === "/api/v1/character-studio/characters" && request.method() === "GET") body = [];
    else if (path === "/api/v1/character-studio/projects") body = [];
    else if (path === "/api/v1/character-studio/capabilities") body = { blender: false, ffmpeg: false, piper: false, espeak: false, mfa: false };
    else if (path === "/api/v1/character-studio/characters/71/versions") body = [];
    else if (path === "/api/v1/character-studio/avatar/speak") body = {
      character_id: 71,
      audio_id: null,
      audio_url: null,
      engine: "browser",
      duration_ms: 1200,
      visemes: [],
      alignment_mode: "estimated",
      warning: null,
      browser_speech_fallback: true,
    };
    else if (path === "/api/v1/character-studio/tutor/respond") body = {
      character_id: 71,
      reply: "Binary search halves the sorted search interval at each step.",
      intent: "learning",
      response_mode: "deterministic-local",
      speech: null,
      emotion: "friendly",
      gesture: "presenting",
    };
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(body) });
  });

  await page.goto("/#/character-studio");
  await expect(page.getByRole("heading", { name: /Create a consistent character/i })).toBeVisible();
  await page.getByLabel("Name").fill("Mira");
  await page.getByRole("button", { name: /Create character/i }).click();
  await expect(page.getByText("Character identity created and saved.")).toBeVisible();

  await page.getByRole("button", { name: /Speak text/i }).click();
  await expect(page.getByText(/Speech prepared using browser/i)).toBeVisible();

  await page.getByRole("button", { name: /Ask tutor/i }).click();
  await expect(page.getByText("Binary search halves the sorted search interval at each step.")).toBeVisible();

  expect(calls).toContain("POST /api/v1/character-studio/characters");
  expect(calls).toContain("POST /api/v1/character-studio/avatar/speak");
  expect(calls).toContain("POST /api/v1/character-studio/tutor/respond");
});

test("Creator Studio enforces the draft → review → ready editorial journey", async ({ page }) => {
  const calls: string[] = [];
  let draft: any = null;
  await page.route("**/api/v1/**", async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    calls.push(`${request.method()} ${path}`);
    let body: any = [];
    if (path === "/api/v1/productivity/creator/drafts" && request.method() === "GET") body = draft ? [draft] : [];
    else if (path === "/api/v1/integrations/linkedin/status" || path === "/api/v1/integrations/google/status" || path === "/api/v1/integrations/meta/status") body = { connected: false };
    else if (path === "/api/v1/productivity/creator/drafts" && request.method() === "POST") {
      const input = request.postDataJSON();
      draft = { id: 81, title: input.title, platform: input.platform, body: input.body, audience: input.audience, status: "draft", revision: 1, revisions: [] };
      body = draft;
    } else if (path === "/api/v1/productivity/creator/drafts/81/transition" && request.method() === "POST") {
      const input = request.postDataJSON();
      draft = { ...draft, status: input.state };
      body = draft;
    } else if (path === "/api/v1/productivity/creator/drafts/81" && request.method() === "PATCH") {
      draft = { ...draft, ...request.postDataJSON(), revision: draft.revision + 1 };
      body = draft;
    }
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(body) });
  });

  await page.goto("/#/creator-studio");
  await expect(page.getByRole("heading", { name: /Turn ideas into reviewed content/i })).toBeVisible();
  await page.getByLabel("Working title").fill("A practical engineering lesson");
  await page.getByLabel("Content").fill("A clear explanation of how idempotent APIs prevent duplicate side effects during retries.");
  await page.getByRole("button", { name: /New draft/i }).click();
  await expect(page.getByText(/saved · draft · v1/i)).toBeVisible();

  await page.getByRole("button", { name: /^review$/i }).click();
  await expect(page.getByText(/saved · review · v1/i)).toBeVisible();

  page.once("dialog", (dialog) => dialog.accept("Technical claims checked and example verified."));
  await page.getByRole("button", { name: /^ready$/i }).click();
  await expect(page.getByText(/saved · ready · v1/i)).toBeVisible();

  expect(calls).toContain("POST /api/v1/productivity/creator/drafts");
  expect(calls).toContain("POST /api/v1/productivity/creator/drafts/81/transition");
});
