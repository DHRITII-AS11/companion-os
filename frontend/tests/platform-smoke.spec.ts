import { test, expect } from "@playwright/test";

test("built application loads with accessible primary navigation", async ({ page }) => {
  await page.goto("/app");
  await expect(page).toHaveTitle(/Companion OS/i);
  const navigation = page.getByRole("navigation");
  await expect(navigation).toBeVisible();
  await expect(navigation.getByRole("button", { name: "Overview" })).toBeVisible();
  const academy = page.locator(".sidebar nav button[aria-label=\"Academy\"]");
  await academy.scrollIntoViewIfNeeded();
  await expect(academy).toBeVisible();
  await expect(navigation.getByRole("button", { name: "Settings" })).toBeVisible();
});

test("primary navigation changes the active destination", async ({ page }) => {
  await page.goto("/app");
  const academy = page.locator(".sidebar nav button[aria-label=\"Academy\"]");
  await academy.scrollIntoViewIfNeeded();
  await academy.click();
  await expect(academy).toHaveAttribute("aria-current", "page");

  const daily = page.locator(".sidebar nav button[aria-label=\"Daily\"]");
  await daily.scrollIntoViewIfNeeded();
  await daily.click();
  await expect(daily).toHaveAttribute("aria-current", "page");
  await expect(academy).not.toHaveAttribute("aria-current", "page");
});

test("growth goal creation persists through a browser reload", async ({ page }) => {
  const goalTitle = "Ship a tested learning dashboard";
  await page.goto("/app");
  const browserApiProbe = await page.evaluate(async () => {
    try {
      const response = await fetch("/health");
      return { status: response.status, body: await response.text() };
    } catch (error) {
      return { status: 0, body: String(error) };
    }
  });
  expect(browserApiProbe.status, `Browser cannot reach API: ${browserApiProbe.body}`).toBe(200);
  const browserFailures: string[] = [];
  page.on("requestfailed", (request) => {
    if (request.url().includes("/api/v1/") || request.url().endsWith("/health")) browserFailures.push(`${request.method()} ${request.url()}: ${request.failure()?.errorText}`);
  });
  page.on("pageerror", (error) => browserFailures.push(`pageerror: ${error.message}`));
  page.on("console", (message) => { if (message.type() === "error") browserFailures.push(`console: ${message.text()}`); });
  const growth = page.locator(".sidebar nav button[aria-label=\"Growth\"]");
  await growth.scrollIntoViewIfNeeded();
  await growth.click();
  const goalInput = page.getByPlaceholder("e.g. Finish DSA arrays and strings");
  await goalInput.fill(goalTitle);
  await expect(goalInput).toHaveValue(goalTitle);
  const saveGoal = page.getByRole("button", { name: /Save goal/ });
  await expect(saveGoal).toBeEnabled();
  await saveGoal.scrollIntoViewIfNeeded();
  await expect(saveGoal).toBeVisible();
  const createResponse = page.waitForResponse((response) =>
    response.url().includes("/api/v1/resources/goal") && response.request().method() === "POST",
    { timeout: 10_000 },
  );
  const listResponse = page.waitForResponse((response) =>
    response.url().includes("/api/v1/resources/goal") && response.request().method() === "GET",
    { timeout: 10_000 },
  );
  await saveGoal.click({ timeout: 5_000 });
  let created;
  try { created = await createResponse; }
  catch (error) { throw new Error(`No goal POST response. Browser failures: ${browserFailures.join(" | ") || "none"}; ${String(error)}`); }
  const createBody = await created.text();
  expect(created.ok(), `Goal creation failed: ${created.status()} ${createBody}`).toBeTruthy();
  const listed = await listResponse;
  const records = await listed.json();
  expect(records.some((record: { title?: string }) => record.title === goalTitle), "Saved goal must be returned by the owner-scoped resource list").toBeTruthy();
  await expect(page.getByRole("status")).toContainText("Goal saved.");
  await expect(page.getByText(goalTitle)).toBeVisible();

  await page.reload();
  await page.getByRole("navigation").getByRole("button", { name: "Growth", exact: true }).click();
  await expect(page.getByText(goalTitle)).toBeVisible();
});

test("navigation is keyboard operable", async ({ page }) => {
  await page.goto("/app");
  const settings = page.getByRole("navigation").getByRole("button", { name: /Settings/ });
  await settings.focus();
  await page.keyboard.press("Enter");
  await expect(settings).toHaveAttribute("aria-current", "page");
});

test("application shell remains usable at a narrow viewport", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/app");
  await expect(page.locator(".app-shell")).toBeVisible();
  const dimensions = await page.evaluate(() => ({
    viewport: document.documentElement.clientWidth,
    content: document.documentElement.scrollWidth,
  }));
  expect(dimensions.content).toBeLessThanOrEqual(dimensions.viewport + 1);
});
