import { expect, test } from "@playwright/test";

test.describe("WS-07 public Landing browser conformance", () => {
  test("skip link is the first keyboard stop and moves focus into the main landmark", async ({ page }) => {
    await page.goto("/");

    await page.keyboard.press("Tab");
    const skip = page.getByRole("link", { name: "Skip to content" });
    await expect(skip).toBeFocused();
    await expect(skip).toBeVisible();

    await page.keyboard.press("Enter");
    await expect(page).toHaveURL(/#cos-main$/);
    await expect(page.locator("main#cos-main")).toBeVisible();
  });

  test("mobile landing content and capability cards remain inside the viewport", async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/");

    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    await expect(page.getByRole("navigation", { name: "Main navigation" })).toBeVisible();
    await expect(page.locator(".cos-landing__capability-card")).toHaveCount(4);

    const dimensions = await page.evaluate(() => ({
      viewport: document.documentElement.clientWidth,
      document: document.documentElement.scrollWidth,
    }));
    expect(dimensions.document).toBeLessThanOrEqual(dimensions.viewport);

    const cards = await page.locator(".cos-landing__capability-card").all();
    const first = await cards[0].boundingBox();
    const second = await cards[1].boundingBox();
    expect(first).not.toBeNull();
    expect(second).not.toBeNull();
    expect(second!.y).toBeGreaterThan(first!.y + first!.height - 1);
  });

  test("public page exposes one primary heading and valid in-page navigation targets", async ({ page }) => {
    await page.goto("/");

    await expect(page.locator("h1")).toHaveCount(1);
    const sectionLinks = page.locator('.cos-landing__nav a[href^="#"]');
    await expect(sectionLinks).toHaveCount(3);

    for (const link of await sectionLinks.all()) {
      const href = await link.getAttribute("href");
      expect(href).toBeTruthy();
      await expect(page.locator(href!)).toHaveCount(1);
    }

    await expect(page.getByRole("main")).toHaveCount(1);
    await expect(page.getByRole("contentinfo")).toHaveCount(1);
  });

  test("mobile capability cards stack into a single column without changing workspace destinations", async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/");

    const cards = await page.locator(".cos-landing__capability-card").all();
    expect(cards).toHaveLength(4);

    const boxes = await Promise.all(cards.map((card) => card.boundingBox()));
    expect(boxes.every(Boolean)).toBe(true);
    for (let index = 1; index < boxes.length; index += 1) {
      expect(boxes[index]!.y).toBeGreaterThan(boxes[index - 1]!.y + boxes[index - 1]!.height - 1);
    }

    for (const card of cards) {
      await expect(card).toHaveAttribute("href", "/app#/overview");
    }
  });

  test("companion stage responds to reduced-motion preference changes without retaining WebGL", async ({ page }) => {
    await page.goto("/");
    const preview = page.getByTestId("landing-companion-preview");
    await preview.scrollIntoViewIfNeeded();
    await expect(preview.locator(".avatar-stage")).toHaveCount(1);

    await page.emulateMedia({ reducedMotion: "reduce" });
    await expect(
      preview.getByRole("img", { name: /Static Companion preview shown because reduced motion is enabled/i })
    ).toBeVisible();
    await expect(preview.locator("canvas")).toHaveCount(0);

    await page.emulateMedia({ reducedMotion: "no-preference" });
    await expect(preview.locator(".avatar-stage")).toHaveCount(1);
  });

  test("companion stage renders when IntersectionObserver is unavailable", async ({ page }) => {
    await page.addInitScript(() => {
      Object.defineProperty(window, "IntersectionObserver", {
        configurable: true,
        value: undefined,
      });
    });
    await page.goto("/");
    const preview = page.getByTestId("landing-companion-preview");
    await preview.scrollIntoViewIfNeeded();
    await expect(preview.locator(".avatar-stage")).toHaveCount(1);
  });

});
