import { test, expect } from "@playwright/test";

test("public landing renders without mounting the authenticated workspace", async ({ page }) => {
  await page.goto("/");
  await expect(page).toHaveTitle(/Companion OS/i);
  await expect(page.getByRole("heading", { name: /One companion\. Every possibility\./i })).toBeVisible();
  await expect(page.getByRole("navigation", { name: "Main navigation" })).toBeVisible();
  await expect(page.getByRole("link", { name: /Skip to content/ })).toHaveAttribute("href", "#cos-main");
  await expect(page.locator(".app-shell")).toHaveCount(0);
  await expect(page.getByRole("region", { name: "Companion visual preview" })).toBeVisible();
  await expect(page.getByRole("link", { name: /Explore Companion OS/ })).toHaveAttribute("href", "/app#/overview");
  await expect(page.getByRole("heading", { name: "One space. Many ways forward." })).toBeVisible();
  await expect(page.locator(".cos-landing__capability-card")).toHaveCount(4);
  await expect(page.getByRole("link", { name: /Learn.*Explore/ })).toHaveAttribute("href", "/app#/overview");
});

test("landing section links navigate to their semantic targets", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("navigation", { name: "Main navigation" }).getByRole("link", { name: "Capabilities" }).click();
  await expect(page).toHaveURL(/#cos-capabilities$/);
  await expect(page.getByRole("heading", { name: "One space. Many ways forward." })).toBeVisible();
  await expect(page.locator(".cos-landing__capability-card")).toHaveCount(4);
});

test("workspace route remains behind the existing authentication gate", async ({ page }) => {
  await page.goto("/app#/overview");
  await expect(page.locator(".app-shell")).toBeVisible();
  await expect(page.getByRole("navigation").getByRole("button", { name: "Overview" })).toBeVisible();
});

test("legacy hash workspace deep links remain supported at the root path", async ({ page }) => {
  await page.goto("/#/overview");
  await expect(page.locator(".app-shell")).toBeVisible();
  await expect(page.getByRole("navigation").getByRole("button", { name: "Overview" })).toBeVisible();
});

test("browser back and forward preserve public section navigation", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("navigation", { name: "Main navigation" }).getByRole("link", { name: "Platform" }).click();
  await expect(page).toHaveURL(/#cos-platform$/);
  await page.goBack();
  await expect(page).toHaveURL(/\/$/);
  await page.goForward();
  await expect(page).toHaveURL(/#cos-platform$/);
});


test("landing hero mounts the existing Companion3D renderer when the preview enters view", async ({ page }) => {
  await page.goto("/");
  const preview = page.getByTestId("landing-companion-preview");
  await preview.scrollIntoViewIfNeeded();
  await expect(preview.locator(".avatar-stage")).toHaveCount(1);
  await expect(page.locator(".app-shell")).toHaveCount(0);
});

test("landing hero respects reduced-motion preference without mounting WebGL", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  const preview = page.getByTestId("landing-companion-preview");
  await expect(preview.getByRole("img", { name: /Static Companion preview shown because reduced motion is enabled/i })).toBeVisible();
  await expect(preview.locator("canvas")).toHaveCount(0);
});


test("landing hero presents an accurate accessible fallback when WebGL is unavailable", async ({ page }) => {
  await page.addInitScript(() => {
    const originalGetContext = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function (this: HTMLCanvasElement, type: string, ...args: unknown[]) {
      if (["webgl", "webgl2", "experimental-webgl"].includes(type)) return null;
      return Reflect.apply(originalGetContext, this, [type, ...args]) as RenderingContext | null;
    } as typeof HTMLCanvasElement.prototype.getContext;
  });
  await page.goto("/");
  const preview = page.getByTestId("landing-companion-preview");
  await preview.scrollIntoViewIfNeeded();
  const fallback = preview.locator(".avatar-stage-fallback");
  await expect(fallback).toBeVisible();
  await expect(fallback).toHaveAttribute("aria-label", "3D Companion preview is unavailable in this browser.");
  await expect(fallback).toHaveText("3D preview unavailable in this browser.");
  await expect(fallback).not.toContainText("chat remains available");
});

test("landing palette offers four accessible modes and persists the selected mode", async ({ page }) => {
  await page.goto("/");
  const picker = page.getByRole("group", { name: "Landing page colour mode" });
  const sakura = picker.getByRole("button", { name: "Sakura colour mode" });
  const aurora = picker.getByRole("button", { name: "Aurora colour mode" });
  const ember = picker.getByRole("button", { name: "Ember colour mode" });
  const glacier = picker.getByRole("button", { name: "Glacier colour mode" });
  await expect(picker.getByRole("button")).toHaveCount(4);
  await expect(sakura).toHaveAttribute("aria-pressed", "true");
  await aurora.click();
  await expect(page.locator(".cos-landing")).toHaveAttribute("data-palette", "aurora");
  await expect(aurora).toHaveAttribute("aria-pressed", "true");
  await expect(sakura).toHaveAttribute("aria-pressed", "false");
  await ember.click();
  await expect(page.locator(".cos-landing")).toHaveAttribute("data-palette", "ember");
  await glacier.click();
  await expect(page.locator(".cos-landing")).toHaveAttribute("data-palette", "glacier");
  await page.reload();
  await expect(page.locator(".cos-landing")).toHaveAttribute("data-palette", "glacier");
});

test("landing companion presents its introduction and keeps conversation behind principal sign-in", async ({ page }) => {
  await page.goto("/");
  const assistant = page.getByRole("region", { name: "Talk with your Companion" });
  await expect(assistant.getByText(/Hello, and welcome to Companion OS/i)).toBeVisible();
  await expect(assistant.getByRole("button", { name: /Hear the introduction/i })).toBeVisible();
  await expect(assistant.getByRole("link", { name: /Sign in to chat/i })).toHaveAttribute("href", "/app#/overview");
  await expect(assistant.getByRole("textbox", { name: /Ask Companion OS a question/i })).toHaveCount(0);
});

test("authenticated landing binds the selected Character Studio identity to voice controls", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("companion_api_token", "test-principal-token"));
  await page.route("**/api/v1/character-studio/characters", route => route.fulfill({
    status: 200, contentType: "application/json",
    body: JSON.stringify([{ id: 73, title: "Landing Companion", language: "en-IN" }]),
  }));
  await page.goto("/");
  const assistant = page.getByRole("region", { name: "Talk with your Companion" });
  await expect.poll(() => page.locator(".cos-landing").getAttribute("data-palette")).toBe("sakura");
  await expect(assistant.getByRole("button", { name: "Start voice conversation" })).toBeEnabled();
  await expect(page.getByTestId("landing-companion-preview")).toBeVisible();
});
