import { expect, test } from "@playwright/test";

async function prepareMount(page: import("@playwright/test").Page) {
  await page.goto("/");
  await page.evaluate(() => {
    const mount = document.createElement("div");
    mount.id = "capability-test-mount";
    mount.style.width = "100%";
    document.body.appendChild(mount);
  });
}

async function loadHarness(page: import("@playwright/test").Page) {
  return page.evaluate(async () => {
    const load = new Function("return import('/src/capabilities/CapabilityCardTestHarness.tsx')") as () => Promise<{
      mountCapabilityCard: (mountId: string, availability: string, withAction: boolean) => () => void;
      mountCapabilityExplorer: (mountId: string) => () => void;
    }>;
    return load();
  });
}

test("capability card renders semantic metadata and only supplied actions", async ({ page }) => {
  await prepareMount(page);
  const harness = await loadHarness(page);
  await page.evaluate(async () => {
    const load = new Function("return import('/src/capabilities/CapabilityCardTestHarness.tsx')") as () => Promise<any>;
    const module = await load();
    module.mountCapabilityCard("capability-test-mount", "available", true);
  });

  await expect(page.getByRole("article")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Research Assistant" })).toBeVisible();
  await expect(page.getByText("Guest access")).toBeVisible();
  await expect(page.getByText("No", { exact: true })).toHaveCount(0);
  await expect(page.getByText("Implemented", { exact: true })).toHaveCount(0);
  await page.getByRole("button", { name: "Open Research Assistant" }).click();
  await expect(page.locator("body")).toHaveAttribute("data-capability-action-count", "1");
  void harness;
});

test("unavailable capability never renders an explore action", async ({ page }) => {
  await prepareMount(page);
  await page.evaluate(async () => {
    const load = new Function("return import('/src/capabilities/CapabilityCardTestHarness.tsx')") as () => Promise<any>;
    const module = await load();
    module.mountCapabilityCard("capability-test-mount", "unavailable", true);
  });
  await expect(page.getByText("Unavailable", { exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: /Open Research Assistant/ })).toHaveCount(0);
});

test("details panel supports Escape and restores focus to the invoking card", async ({ page }) => {
  await prepareMount(page);
  await page.evaluate(async () => {
    const load = new Function("return import('/src/capabilities/CapabilityCardTestHarness.tsx')") as () => Promise<any>;
    const module = await load();
    module.mountCapabilityExplorer("capability-test-mount");
  });
  const action = page.getByRole("button", { name: "Open Research Assistant" });
  await action.click();
  const close = page.getByRole("button", { name: "Close capability details" });
  await expect(close).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(page.getByTestId("capability-details")).toHaveCount(0);
  await expect(action).toBeFocused();
});

test("search is labelled and explorer remains usable at a narrow viewport", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await prepareMount(page);
  await page.evaluate(async () => {
    const load = new Function("return import('/src/capabilities/CapabilityCardTestHarness.tsx')") as () => Promise<any>;
    const module = await load();
    module.mountCapabilityExplorer("capability-test-mount");
  });
  const search = page.getByRole("searchbox", { name: "Search capabilities" });
  await expect(search).toBeVisible();
  await search.fill("does-not-exist");
  await expect(page.getByRole("status")).toContainText("No capabilities match this search");
  const dimensions = await page.locator("#capability-test-mount").evaluate((element) => ({
    width: element.clientWidth,
    scrollWidth: element.scrollWidth,
  }));
  expect(dimensions.scrollWidth).toBeLessThanOrEqual(dimensions.width + 1);
});
