import { test, expect } from "@playwright/test";

const MASTER_TOKEN = "M".repeat(48);
const INITIAL_TOKEN = process.env.E2E_INITIAL_TOKEN;

test("real browser bearer login, token rotation, logout and revocation", async ({ page, request }) => {
  expect(INITIAL_TOKEN, "Playwright auth config must generate a test principal token").toBeTruthy();
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Welcome back." })).toBeVisible();
  await page.getByLabel("Access token").fill(INITIAL_TOKEN!);
  await page.getByRole("button", { name: "Sign in securely" }).click();
  await expect(page.getByRole("button", { name: /local · Sign out/ })).toBeVisible();
  expect(await page.evaluate(() => localStorage.getItem("companion_api_token"))).toBe(INITIAL_TOKEN);

  const rotated = await request.post("http://127.0.0.1:8000/api/v1/auth/tokens/rotate", {
    headers: { Authorization: `Bearer ${MASTER_TOKEN}` },
    data: { handle: "local" },
  });
  expect(rotated.ok(), await rotated.text()).toBeTruthy();
  const freshToken = (await rotated.json()).access_token;
  expect(freshToken).not.toBe(INITIAL_TOKEN);

  await page.getByRole("button", { name: /local · Sign out/ }).click();
  await expect(page.getByRole("heading", { name: "Welcome back." })).toBeVisible();
  await page.getByLabel("Access token").fill(freshToken);
  await page.getByRole("button", { name: "Sign in securely" }).click();
  await expect(page.getByRole("button", { name: /local · Sign out/ })).toBeVisible();
  expect(await page.evaluate(() => localStorage.getItem("companion_api_token"))).toBe(freshToken);

  await page.getByRole("button", { name: /local · Sign out/ }).click();
  await expect(page.getByRole("heading", { name: "Welcome back." })).toBeVisible();
  await page.getByLabel("Access token").fill(freshToken);
  await page.getByRole("button", { name: "Sign in securely" }).click();
  await expect(page.getByRole("alert")).toContainText("revoked");
  expect(await page.evaluate(() => localStorage.getItem("companion_api_token"))).toBeNull();
});