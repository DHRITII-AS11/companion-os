import { expect, test, type Page } from "@playwright/test";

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

async function openCompanion(page: Page) {
  await page.route("**/api/v1/**", async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    let body: unknown = [];
    if (path === "/api/v1/character-studio/characters" && request.method() === "GET") body = [character];
    else if (path === "/api/v1/character-studio/projects") body = [];
    else if (path === "/api/v1/character-studio/capabilities") body = {
      blender: true, ffmpeg: false, piper: false, espeak: false, mfa: false,
    };
    else if (path === "/api/v1/character-studio/characters/71/versions") body = [];
    else if (path === "/api/v1/character-studio/characters/71/export/glb" && request.method() === "POST") {
      body = { glb_url: "/test-assets/companion.glb" };
    }
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(body) });
  });

  await page.goto("/#/character-studio");
  await expect(page.getByRole("heading", { name: /Speak with the selected character/i })).toBeVisible();
  await page.getByRole("button", { name: /Export 3D GLB/i }).click();
  const viewer = page.locator(".avatar-stage");
  await expect(viewer).toHaveAttribute("data-model-loaded", "true", { timeout: 20_000 });
  return viewer;
}

async function addCard(page: Page, options: { id?: string; availability?: string } = {}) {
  await page.evaluate(({ id, availability }) => {
    document.querySelector(".ws07-test-capability-explorer")?.remove();
    const explorer = document.createElement("section");
    explorer.className = "cos-capability-explorer ws07-test-capability-explorer";
    const card = document.createElement("article");
    card.className = "cos-capability-card";
    card.dataset.capabilityId = id;
    if (availability) card.dataset.availability = availability;
    const action = document.createElement("button");
    action.type = "button";
    action.className = "cos-capability-card__action";
    action.textContent = "Explore";
    card.append(action);
    explorer.append(card);
    document.body.append(explorer);
  }, { id: options.id ?? "capability.calendar", availability: options.availability });
  return page.locator(".ws07-test-capability-explorer .cos-capability-card__action");
}

async function pointerEvent(page: Page, action: "pointerover" | "pointerout") {
  await page.locator(".ws07-test-capability-explorer button").dispatchEvent(action, { relatedTarget: null });
}

test("semantic capability-card DOM interactions drive only transient Companion reactions", async ({ page }) => {
  const viewer = await openCompanion(page);
  const action = await addCard(page);

  await pointerEvent(page, "pointerover");
  await expect(viewer).toHaveAttribute("data-card-interaction", "hover");
  await expect(viewer).toHaveAttribute("data-card-capability-id", "capability.calendar");
  await expect(viewer).toHaveAttribute("data-active-expression", "curious");
  await expect(viewer).toHaveAttribute("data-holographic-intensity", "0.30");

  await pointerEvent(page, "pointerout");
  await expect(viewer).not.toHaveAttribute("data-card-interaction", "hover");
  await expect(viewer).toHaveAttribute("data-holographic-intensity", "0.18");

  await action.focus();
  await expect(viewer).toHaveAttribute("data-card-interaction", "focus");
  await expect(viewer).toHaveAttribute("data-card-capability-id", "capability.calendar");

  await action.blur();
  await expect(viewer).not.toHaveAttribute("data-card-interaction", "focus");

  await action.click();
  await expect(viewer).toHaveAttribute("data-card-interaction", "selected");
  await expect(viewer).toHaveAttribute("data-card-capability-id", "capability.calendar");
  await expect(viewer).toHaveAttribute("data-active-expression", "happy");
  await expect(viewer).toHaveAttribute("data-holographic-intensity", "0.38");
});

test("authoritative task and voice activity take priority over card reactions", async ({ page }) => {
  const viewer = await openCompanion(page);
  await addCard(page);
  await page.evaluate(() => window.dispatchEvent(new CustomEvent("companion:state.v1", { detail: {
    version: 1,
    event_id: "ws07-card-task-working",
    occurred_at: new Date().toISOString(),
    source: "intelligence",
    task_id: "ws07-task-1",
    sequence: 1,
    status_version: 1,
    state: "working",
  } })));

  await pointerEvent(page, "pointerover");
  await expect(viewer).toHaveAttribute("data-companion-state", "working");
  await expect(viewer).not.toHaveAttribute("data-card-interaction", "hover");
  await expect(viewer).toHaveAttribute("data-holographic-intensity", "0.82");

  await page.evaluate(() => window.dispatchEvent(new CustomEvent("companion:state.v1", { detail: {
    version: 1,
    event_id: "ws07-card-task-idle",
    occurred_at: new Date().toISOString(),
    source: "intelligence",
    task_id: "ws07-task-1",
    sequence: 2,
    status_version: 2,
    state: "idle",
  } })));
  await pointerEvent(page, "pointerover");
  await expect(viewer).toHaveAttribute("data-card-interaction", "hover");

  await page.evaluate(() => window.dispatchEvent(new CustomEvent("companion-voice-activity", {
    detail: { active: true },
  })));
  await expect(viewer).not.toHaveAttribute("data-card-interaction", "hover");
  await expect(viewer).toHaveAttribute("data-active-expression", "listening");

  await page.evaluate(() => window.dispatchEvent(new CustomEvent("companion-voice-activity", {
    detail: { active: false },
  })));
  await expect(viewer).toHaveAttribute("data-card-interaction", "hover");
});

test("unavailable or malformed capability cards are ignored and reduced motion suppresses reactions", async ({ page }) => {
  const viewer = await openCompanion(page);

  await addCard(page, { id: "../private" });
  await pointerEvent(page, "pointerover");
  await expect(viewer).not.toHaveAttribute("data-card-interaction", "hover");

  await addCard(page, { id: "capability.calendar", availability: "unavailable" });
  await pointerEvent(page, "pointerover");
  await expect(viewer).not.toHaveAttribute("data-card-interaction", "hover");

  await addCard(page);
  await page.emulateMedia({ reducedMotion: "reduce" });
  await expect(viewer).toHaveAttribute("data-reduced-motion", "true");
  await pointerEvent(page, "pointerover");
  await expect(viewer).not.toHaveAttribute("data-card-interaction", "hover");
  await expect(viewer).toHaveAttribute("data-holographic-intensity", "0.18");
});
