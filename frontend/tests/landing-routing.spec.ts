import { test, expect } from "@playwright/test";

test("public landing renders without mounting the authenticated workspace", async ({ page }) => {
  await page.goto("/");
  await expect(page).toHaveTitle(/Companion OS/i);
  await expect(page.getByRole("heading", { name: /One companion\. Every possibility\./i })).toBeVisible();
  await expect(page.getByRole("navigation", { name: "Main navigation" })).toBeVisible();
  await expect(page.getByRole("link", { name: /Skip to content/ })).toHaveAttribute("href", "#cos-main");
  await expect(page.locator(".app-shell")).toHaveCount(0);
  await expect(page.getByRole("link", { name: /Explore Companion OS/ })).toHaveAttribute("href", "/app#/overview");
});

test("landing section links navigate to their semantic targets", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("navigation", { name: "Main navigation" }).getByRole("link", { name: "Capabilities" }).click();
  await expect(page).toHaveURL(/#cos-capabilities$/);
  await expect(page.getByRole("heading", { name: "From curiosity to capability." })).toBeVisible();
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
