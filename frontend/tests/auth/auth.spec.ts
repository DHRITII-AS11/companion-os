import { test, expect } from "@playwright/test";

const MASTER_TOKEN = "M".repeat(48);

test("real browser bearer login, logout and revoked-token rejection", async ({ page, request }) => {
  const handle = `browser-${Date.now()}`;
  // Provision outside the browser UI: the master credential never enters page context.
  const provisioned = await request.post("http://127.0.0.1:8000/api/v1/auth/principals", {
    headers: { Authorization: `Bearer ${MASTER_TOKEN}` },
    data: { handle, display_name: "Browser Acceptance Learner" },
  });
  expect(provisioned.status(), await provisioned.text()).toBe(201);
  const initialToken = (await provisioned.json()).access_token;

  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Welcome back." })).toBeVisible();
  await page.getByLabel("Access token").fill(initialToken);
  await page.getByRole("button", { name: "Sign in securely" }).click();
  await expect(page.getByRole("button", { name: /Browser Acceptance Learner · Sign out/ })).toBeVisible();
  expect(await page.evaluate(() => localStorage.getItem("companion_api_token"))).toBe(initialToken);

  // Rotate through the privileged recovery API to obtain a second independent session.
  const rotated = await request.post("http://127.0.0.1:8000/api/v1/auth/tokens/rotate", {
    headers: { Authorization: `Bearer ${MASTER_TOKEN}` },
    data: { handle },
  });
  expect(rotated.ok()).toBeTruthy();
  const freshToken = (await rotated.json()).access_token;
  expect(freshToken).not.toBe(initialToken);

  await page.getByRole("button", { name: /Browser Acceptance Learner · Sign out/ }).click();
  await expect(page.getByRole("heading", { name: "Welcome back." })).toBeVisible();
  await page.getByLabel("Access token").fill(freshToken);
  await page.getByRole("button", { name: "Sign in securely" }).click();
  await expect(page.getByRole("button", { name: /Browser Acceptance Learner · Sign out/ })).toBeVisible();
  expect(await page.evaluate(() => localStorage.getItem("companion_api_token"))).toBe(freshToken);

  await page.getByRole("button", { name: /Browser Acceptance Learner · Sign out/ }).click();
  await expect(page.getByRole("heading", { name: "Welcome back." })).toBeVisible();
  await page.getByLabel("Access token").fill(freshToken);
  await page.getByRole("button", { name: "Sign in securely" }).click();
  await expect(page.getByRole("alert")).toContainText("revoked");
  expect(await page.evaluate(() => localStorage.getItem("companion_api_token"))).toBeNull();
});
