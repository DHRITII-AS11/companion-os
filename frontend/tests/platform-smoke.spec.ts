import { test, expect } from "@playwright/test";

test("built application loads with accessible primary navigation", async ({ page }) => {
  await page.goto("/");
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
  await page.goto("/");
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
  await page.goto("/");
  const growth = page.locator(".sidebar nav button[aria-label=\"Growth\"]");
  await growth.scrollIntoViewIfNeeded();
  await growth.click();
  await page.getByPlaceholder("e.g. Finish DSA arrays and strings").fill(goalTitle);
  await page.getByRole("button", { name: /Save goal/ }).click();
  await expect(page.getByText(goalTitle)).toBeVisible();

  await page.reload();
  await page.getByRole("navigation").getByRole("button", { name: "Growth", exact: true }).click();
  await expect(page.getByText(goalTitle)).toBeVisible();
});

test("navigation is keyboard operable", async ({ page }) => {
  await page.goto("/");
  const settings = page.getByRole("navigation").getByRole("button", { name: /Settings/ });
  await settings.focus();
  await page.keyboard.press("Enter");
  await expect(settings).toHaveAttribute("aria-current", "page");
});

test("application shell remains usable at a narrow viewport", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await expect(page.locator(".app-shell")).toBeVisible();
  const dimensions = await page.evaluate(() => ({
    viewport: document.documentElement.clientWidth,
    content: document.documentElement.scrollWidth,
  }));
  expect(dimensions.content).toBeLessThanOrEqual(dimensions.viewport + 1);
});
