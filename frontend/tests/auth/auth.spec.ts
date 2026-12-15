import { test, expect } from "@playwright/test";
import { execFileSync } from "node:child_process";

const SIGNING_SECRET = "companion-ci-signing-secret-2026-unique";

test("real browser bearer login, logout and revoked-token rejection", async ({ page }) => {
  const handle = `browser-${Date.now()}`;
  const python = [
    "import json",
    "from app.db import SessionLocal",
    "from app.models import UserIdentity",
    "from app.security import issue_principal_token",
    `identity = UserIdentity(id="browser-${Date.now()}", handle="${handle}", display_name="Browser Acceptance Learner", is_active=True)`,
    "with SessionLocal() as db:",
    "    db.add(identity)",
    "    db.commit()",
    "    token = issue_principal_token(identity.id, token_version=identity.token_version)",
    "    expired_token = issue_principal_token(identity.id, now=1, ttl_seconds=60, token_version=identity.token_version)",
    "print(json.dumps(dict(token=token, expired_token=expired_token)))",
  ].join("\n");
  const output = execFileSync("python", ["-c", python], {
    cwd: "../backend",
    env: {
      ...process.env,
      ENVIRONMENT: "test",
      DATABASE_URL: "sqlite:///./playwright-auth-e2e.db",
      PRINCIPAL_TOKEN_SECRET: SIGNING_SECRET,
    },
    encoding: "utf8",
  });
  const { token: initialToken, expired_token: expiredToken } = JSON.parse(output);
  expect(initialToken).toBeTruthy();
  expect(expiredToken).toBeTruthy();

  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Welcome back." })).toBeVisible();
  await page.getByLabel("Access token").fill(expiredToken);
  await page.getByRole("button", { name: "Sign in securely" }).click();
  await expect(page.getByRole("alert")).toContainText("Invalid or expired bearer token");
  expect(await page.evaluate(() => localStorage.getItem("companion_api_token"))).toBeNull();

  await page.getByLabel("Access token").fill(initialToken);
  await page.getByRole("button", { name: "Sign in securely" }).click();
  await expect(page.getByRole("button", { name: /Browser Acceptance Learner · Sign out/ })).toBeVisible();
  expect(await page.evaluate(() => localStorage.getItem("companion_api_token"))).toBe(initialToken);

  await page.getByRole("button", { name: /Browser Acceptance Learner · Sign out/ }).click();
  await expect(page.getByRole("heading", { name: "Welcome back." })).toBeVisible();
  await page.getByLabel("Access token").fill(initialToken);
  await page.getByRole("button", { name: "Sign in securely" }).click();
  await expect(page.getByRole("alert")).toContainText("revoked");
  expect(await page.evaluate(() => localStorage.getItem("companion_api_token"))).toBeNull();
});
