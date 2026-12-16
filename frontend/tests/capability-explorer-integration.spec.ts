import { test, expect } from "@playwright/test";

const principalCatalogue = {
  data: {
    items: [
      { id: "resource.search", version: "1.0.0", name: "Search workspace resources", description: "Search your own resources and approved shared catalogue items.", category: "research", risk_tier: "A1", guest_allowed: false, requires_confirmation: false, availability: "available" },
      { id: "memory.search", version: "1.0.0", name: "Search personal memory", description: "Find matching records in your own private memory.", category: "productivity", risk_tier: "A1", guest_allowed: false, requires_confirmation: false, availability: "available" },
    ],
  },
  meta: { api_version: "1.0", request_id: "req-capability-test", served_at: "2026-12-16T00:00:00Z" },
};

type CapabilityRoute = (route: import("@playwright/test").Route) => Promise<void>;

async function mockWorkspaceApi(page, capabilityRoute?: CapabilityRoute) {
  await page.route("**/api/v1/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path.endsWith("/landing/capabilities") && capabilityRoute) {
      await capabilityRoute(route);
      return;
    }
    let body = [];
    if (path.endsWith("/analytics")) body = { total_records: 0, completed_records: 0, memory_count: 0, workflow_count: 0 };
    else if (path.endsWith("/implementation")) body = [];
    else if (path.endsWith("/landing/capabilities")) body = { data: { items: [] }, meta: { api_version: "1.0", request_id: "req-empty", served_at: "2026-12-16T00:00:00Z" } };
    else if (path.endsWith("/resources/goal") || path.endsWith("/resources/workspace") || path.endsWith("/resources/reminder") || path.endsWith("/resources/feed_item")) body = [];
    else if (path.includes("/proactive/")) body = [];
    else if (path.includes("/intelligence/")) body = {};
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(body) });
  });
}

async function openExplorer(page) {
  await mockWorkspaceApi(page);
  await page.goto("/app#/capabilities");
  await expect(page.locator(".app-shell")).toBeVisible();
  await page.getByRole("button", { name: "Capabilities" }).click();
  await expect(page.getByTestId("authenticated-capability-explorer")).toBeVisible();
}

test("public Landing remains metadata-only and routes capability discovery through sign-in", async ({ page }) => {
  let capabilityRequests = 0;
  await page.route("**/api/v1/landing/capabilities", async (route) => {
    capabilityRequests += 1;
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(principalCatalogue) });
  });
  await page.goto("/");
  await expect(page.locator(".app-shell")).toHaveCount(0);
  await expect(page.getByTestId("authenticated-capability-explorer")).toHaveCount(0);
  await expect(page.getByRole("link", { name: /Sign in to explore your capabilities/ })).toHaveAttribute("href", "/app#/capabilities");
  expect(capabilityRequests).toBe(0);
});

test("authenticated shell mounts the actual Chat 05 explorer and renders server catalogue cards", async ({ page }) => {
  await mockWorkspaceApi(page, async (route) => {
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(principalCatalogue) });
  });
  await page.goto("/app");
  await page.getByRole("button", { name: "Capabilities" }).click();
  await expect(page.getByTestId("authenticated-capability-explorer")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Search workspace resources" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Search personal memory" })).toBeVisible();
  await expect(page.getByRole("button", { name: "All capabilities" })).toBeVisible();
});

test("authenticated explorer exposes a truthful empty state when the server catalogue is empty", async ({ page }) => {
  await openExplorer(page);
  await expect(page.getByTestId("capability-empty")).toContainText("No capabilities are currently available");
  await expect(page.getByTestId("capability-error")).toHaveCount(0);
});

test("authenticated explorer announces loading while the catalogue request is pending", async ({ page }) => {
  await mockWorkspaceApi(page, async (route) => {
    await new Promise((resolve) => setTimeout(resolve, 250));
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(principalCatalogue) });
  });
  await page.goto("/app");
  await page.getByRole("button", { name: "Capabilities" }).click();
  await expect(page.getByTestId("capability-loading")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Search workspace resources" })).toBeVisible();
});

test("malformed catalogue payload is rejected atomically instead of partially rendered", async ({ page }) => {
  await mockWorkspaceApi(page, async (route) => {
    const malformed = structuredClone(principalCatalogue);
    malformed.data.items[1].version = "not-a-semver";
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(malformed) });
  });
  await page.goto("/app");
  await page.getByRole("button", { name: "Capabilities" }).click();
  await expect(page.getByTestId("capability-error")).toContainText("malformed data");
  await expect(page.getByRole("heading", { name: "Search workspace resources" })).toHaveCount(0);
});

test("API failures expose retry without crashing the authenticated shell", async ({ page }) => {
  let attempts = 0;
  let allowSuccess = false;
  await mockWorkspaceApi(page, async (route) => {
    attempts += 1;
    if (!allowSuccess) {
      await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "Capability service temporarily unavailable." }) });
    } else {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(principalCatalogue) });
    }
  });
  await page.goto("/app");
  await page.getByRole("button", { name: "Capabilities" }).click();
  await expect(page.getByTestId("capability-error")).toContainText("Capability service temporarily unavailable.");
  const attemptsBeforeRetry = attempts;
  allowSuccess = true;
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.getByRole("heading", { name: "Search personal memory" })).toBeVisible();
  expect(attempts).toBeGreaterThan(attemptsBeforeRetry);
  await expect(page.locator(".app-shell")).toBeVisible();
});

test("expired or absent principal session is denied and directs the user to sign in", async ({ page }) => {
  await mockWorkspaceApi(page, async (route) => {
    await route.fulfill({ status: 401, contentType: "application/json", body: JSON.stringify({ detail: "A valid principal access token is required" }) });
  });
  await page.goto("/app");
  await page.getByRole("button", { name: "Capabilities" }).click();
  await expect(page.getByTestId("capability-error")).toContainText("Sign-in required");
  await expect(page.getByRole("link", { name: "Return to sign in" })).toHaveAttribute("href", "/app#/overview");
});
