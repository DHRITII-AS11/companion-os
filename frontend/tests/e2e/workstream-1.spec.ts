import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

async function mockApi(page, failingAnalytics = false) {
  page.on("pageerror", (error) => console.error("BROWSER PAGE ERROR:", error.stack || error.message));
  page.on("console", (message) => { if (message.type() === "error") console.error("BROWSER CONSOLE ERROR:", message.text()); });
  await page.route("**/api/v1/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (failingAnalytics && path.endsWith("/analytics")) {
      await route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "Analytics temporarily unavailable." }) });
      return;
    }
    let body = [];
    if (path.endsWith("/analytics")) body = { total_records: 3, completed_records: 1, memory_count: 2, workflow_count: 1 };
    else if (path.endsWith("/implementation")) body = [];
    else if (path.endsWith("/proactive/summary")) body = { unread: 0 };
    else if (path.endsWith("/proactive/notifications")) body = [];
    else if (path.endsWith("/resources/goal")) body = [{ id: 1, type: "goal", title: "Finish Workstream 1", status: "active", payload: { progress: 60, category: "product" } }];
    else if (path.endsWith("/resources/workspace")) body = [{ id: 2, type: "workspace", title: "Companion OS", status: "active", payload: {} }];
    else if (path.endsWith("/resources/reminder")) body = [{ id: 3, type: "reminder", title: "Review acceptance tests", status: "active", payload: { due_at: "2026-12-06T18:00:00+05:30" } }];
    else if (path.endsWith("/resources/feed_item")) body = [{ id: 4, type: "feed_item", title: "Read API reliability notes", status: "active", payload: { category: "Engineering", estimated_minutes: 15, completed: false } }];
    else if (path.endsWith("/analytics/growth")) body = { active_days: 3, completed_records: 2, trend: "steady", activity: [{ date: "2026-12-05", events: 2 }, { date: "2026-12-06", events: 1 }] };
    else if (path.endsWith("/analytics/personal")) body = { consent: { analytics_enabled: true, reason: "enabled" }, evidence: { event_count: 2, active_days: 2, current_streak_days: 1 }, focus: { completed_minutes: 30 }, skill_evidence: [], quality_note: "Test fixture." };
    else if (path.endsWith("/daily-os/consent")) body = { analytics_enabled: false, retention_days: 365 };
    else if (path.endsWith("/daily-os/profile")) body = { display_name: "", experience_level: "beginner", interests: [], preferred_learning_modes: ["practice"], available_minutes_per_day: 90, available_days: [0,1,2,3,4,5,6], constraints: [] };
    else if (path.endsWith("/daily-os/learner-state")) body = { event_count: 0, active_days: 0, minutes_recorded: 0, data_quality: "no evidence", skills: {} };
    else if (path.endsWith("/daily-os/activity?days=30&limit=100")) body = [];
    else if (path.endsWith("/daily-os/schedule")) body = { items: [] };
    else if (path.endsWith("/daily-os/model/evaluation")) body = { trained: false, reason: "No assessment data." };
    else if (path.endsWith("/intelligence/context")) body = { generated_at: new Date().toISOString(), memories: [], work_items: [], recent_conversations: [], recent_workflows: [] };
    else if (path.endsWith("/intelligence/knowledge-graph")) body = { nodes: [], edges: [] };
    else if (path.endsWith("/intelligence/learning/adaptive-plan")) body = { plans: [] };
    else if (path.endsWith("/intelligence/recommendations")) body = { recommendations: [] };
    else if (path.endsWith("/intelligence/operations/health")) body = { status: "healthy", database: "connected", checks: {} };
    else if (path.endsWith("/intelligence/agents/operations")) body = { plan_count: 0, tool_execution_count: 0, recent_failures: [], plan_status_counts: {} };
    else if (path.endsWith("/productivity/workspaces")) body = [];
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(body) });
  });
}

test("navigation synchronizes URL, active page and browser history", async ({ page }) => {
  await mockApi(page);
  await page.goto("/app");
  await expect(page.getByRole("heading", { name: "Your personal growth cockpit" })).toBeVisible();
  await expect(page).toHaveURL(/#\/overview$/);
  await page.getByRole("button", { name: /Daily OS/ }).click();
  await expect(page).toHaveURL(/#\/daily-os$/);
  await expect(page.getByRole("button", { name: /Daily OS/ })).toHaveAttribute("aria-current", "page");
  await page.goBack();
  await expect(page).toHaveURL(/#\/overview$/);
  await expect(page.getByRole("heading", { name: "Your personal growth cockpit" })).toBeVisible();
  await page.goForward();
  await expect(page).toHaveURL(/#\/daily-os$/);
});

test("dashboard loads persisted priorities, projects, reminders and learning items", async ({ page }) => {
  await mockApi(page);
  await page.goto("/app");
  await expect(page.getByText("Finish Workstream 1")).toBeVisible();
  await expect(page.getByText("Companion OS", { exact: true })).toBeVisible();
  await expect(page.getByText("Review acceptance tests")).toBeVisible();
  await expect(page.getByText("Read API reliability notes")).toBeVisible();
  await expect(page.getByText("60%")).toBeVisible();
});

test("keyboard users can skip navigation and dismiss notifications with Escape", async ({ page }) => {
  await mockApi(page);
  await page.goto("/app");
  await page.keyboard.press("Tab");
  const skip = page.getByRole("link", { name: "Skip to main content" });
  await expect(skip).toBeFocused();
  await skip.press("Enter");
  await expect(page.locator("#main-content")).toBeFocused();
  const trigger = page.getByRole("button", { name: "Notifications" });
  await trigger.click();
  await expect(page.getByRole("region", { name: "Notifications" })).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("region", { name: "Notifications" })).toBeHidden();
  await expect(trigger).toBeFocused();
});

test("overview exposes no critical WCAG 2.1 A/AA accessibility violations", async ({ page }) => {
  await mockApi(page);
  await page.goto("/app");
  await expect(page.getByRole("heading", { name: "Your personal growth cockpit" })).toBeVisible();
  const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
  expect(results.violations).toEqual([]);
});

test("backend failures are announced and do not crash the application shell", async ({ page }) => {
  await mockApi(page, true);
  await page.goto("/app");
  await expect(page.getByRole("alert")).toContainText("Analytics temporarily unavailable.");
  await expect(page.locator("#main-content")).toBeVisible();
});

test("mobile layout keeps the document within the viewport", async ({ page }) => {
  await mockApi(page);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/app");
  await expect(page.getByRole("heading", { name: "Your personal growth cockpit" })).toBeVisible();
  const dimensions = await page.evaluate(() => ({ width: document.documentElement.clientWidth, scrollWidth: document.documentElement.scrollWidth }));
  expect(dimensions.scrollWidth).toBeLessThanOrEqual(dimensions.width + 1);
});

test("API transport sends request IDs and bearer auth and preserves multipart boundaries", async ({ page }) => {
  let jsonHeaders = {};
  let uploadHeaders = {};
  await page.route("**/api/v1/transport-probe", async (route) => {
    jsonHeaders = route.request().headers();
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ ok: true }) });
  });
  await page.route("**/api/v1/upload-probe", async (route) => {
    uploadHeaders = route.request().headers();
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ uploaded: true }) });
  });
  await page.goto("/app");
  const jsonResult = await page.evaluate(async () => {
    localStorage.setItem("companion_api_token", "test-session-token");
    const { api } = await import("/src/api.ts");
    return api.post("/api/v1/transport-probe", { value: 1 });
  });
  expect(jsonResult).toEqual({ ok: true });
  expect(jsonHeaders["x-request-id"]).toBeTruthy();
  expect(jsonHeaders.authorization).toBe("Bearer test-session-token");
  expect(jsonHeaders["content-type"]).toContain("application/json");

  const uploadResult = await page.evaluate(async () => {
    const { api } = await import("/src/api.ts");
    const form = new FormData();
    form.append("file", new Blob(["companion"], { type: "text/plain" }), "note.txt");
    const response = await api.response("/api/v1/upload-probe", { method: "POST", body: form });
    return response.json();
  });
  expect(uploadResult).toEqual({ uploaded: true });
  expect(uploadHeaders["content-type"]).toContain("multipart/form-data; boundary=");
});

test("API transport distinguishes caller cancellation from timeout", async ({ page }) => {
  await page.goto("/app");
  const message = await page.evaluate(async () => {
    const { api } = await import("/src/api.ts");
    const controller = new AbortController();
    const pending = api.response("/api/v1/cancel-probe", { signal: controller.signal }, 5000);
    controller.abort();
    try { await pending; return "unexpected success"; }
    catch (error) { return error instanceof Error ? error.message : String(error); }
  });
  expect(message).toBe("Request cancelled.");
});

test("growth forms validate and persist goals and reminders", async ({ page }) => {
  await mockApi(page);
  const goalWrites: any[] = [];
  const reminderWrites: any[] = [];
  await page.route("**/api/v1/resources/goal", async (route) => {
    if (route.request().method() === "POST") goalWrites.push(route.request().postDataJSON());
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
  });
  await page.route("**/api/v1/resources/reminder", async (route) => {
    if (route.request().method() === "POST") reminderWrites.push(route.request().postDataJSON());
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
  });
  await page.goto("/app#/growth");
  await page.getByRole("textbox", { name: "Growth goal title" }).fill("Complete Workstream 1");
  await page.getByRole("button", { name: /Save goal/ }).click();
  await expect(page.locator(".alert.success")).toContainText("Goal saved.");
  expect(goalWrites).toHaveLength(1);
  expect(goalWrites[0].title).toBe("Complete Workstream 1");

  await page.getByRole("textbox", { name: "Reminder title" }).fill("Review UX acceptance");
  await page.getByLabel("Reminder due date and time").fill("2026-12-07T09:00");
  await page.getByRole("button", { name: /Schedule reminder/ }).click();
  await expect(page.locator(".alert.success")).toContainText("Reminder scheduled.");
  expect(reminderWrites).toHaveLength(1);
  expect(reminderWrites[0].payload.due_at).toBeTruthy();
});

test("API transport enforces timeouts and returns downloadable binary responses", async ({ page }) => {
  await page.route("**/api/v1/timeout-probe", async (route) => {
    await new Promise((resolve) => setTimeout(resolve, 100));
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ late: true }) }).catch(() => undefined);
  });
  await page.route("**/api/v1/download-probe", async (route) => {
    await route.fulfill({
      status: 200,
      headers: { "content-type": "application/octet-stream", "content-disposition": 'attachment; filename="artifact.bin"', "access-control-expose-headers": "Content-Disposition, X-Request-ID" },
      body: "companion-artifact-bytes",
    });
  });
  await page.goto("/app");
  const timeoutMessage = await page.evaluate(async () => {
    const { api } = await import("/src/api.ts");
    try { await api.response("/api/v1/timeout-probe", {}, 15); return "unexpected success"; }
    catch (error) { return error instanceof Error ? error.message : String(error); }
  });
  expect(timeoutMessage).toBe("Request timed out. Check the connection and retry.");

  const download = await page.evaluate(async () => {
    const { api } = await import("/src/api.ts");
    const result = await api.response("/api/v1/download-probe");
    return { contentType: result.headers.get("content-type"), disposition: result.headers.get("content-disposition"), body: await result.text() };
  });
  expect(download.contentType).toContain("application/octet-stream");
  expect(download.disposition).toContain("artifact.bin");
  expect(download.body).toBe("companion-artifact-bytes");
});

test("major workspace screens pass WCAG 2.1 A/AA axe checks", async ({ page }) => {
  await mockApi(page);
  for (const path of ["/#/daily-os", "/#/intelligence-hub", "/#/workspaces", "/#/agents"]) {
    await page.goto(path);
    await expect(page.locator("#main-content")).toBeVisible();
    const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
    expect(results.violations).toEqual([]);
  }
});

test("light theme preserves WCAG AA text contrast", async ({ page }) => {
  await mockApi(page);
  await page.addInitScript(() => localStorage.setItem("companion-theme", "sakura-day"));
  await page.goto("/app");
  await expect(page.getByRole("heading", { name: "Your personal growth cockpit" })).toBeVisible();
  const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
  expect(results.violations).toEqual([]);
});

test("all primary navigation destinations render without a route crash", async ({ page }) => {
  await mockApi(page);
  await page.addInitScript(() => {
    const original = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function (type, ...args) {
      if (typeof type === "string" && /webgl/i.test(type)) return null;
      return original.call(this, type, ...args);
    };
  });
  await page.goto("/app");
  const destinations = [
    "overview", "intelligence-hub", "daily-os", "daily", "academy",
    "academy-workflows", "engineering-lab", "engineering-arena", "creator-studio",
    "workspaces", "agents", "career-and-earning", "growth", "billing",
    "companion", "character-studio", "theme-studio", "settings",
  ];
  for (let index = 0; index < destinations.length; index += 1) {
    const destination = destinations[index];
    console.log("Checking navigation destination:", destination);
    const item = page.locator(".nav-item").nth(index);
    await item.scrollIntoViewIfNeeded();
    console.log("Navigation item ready:", destination, await item.isVisible());
    await item.click({ timeout: 5000 });
    console.log("Navigation click completed:", destination, page.url());
    await expect(page).toHaveURL(new RegExp(`#/${destination}$`));
    await expect(page.locator(".app-error-fallback"), `Application error boundary rendered for ${destination}`).toHaveCount(0);
    await expect(page.locator("#main-content"), `Main landmark missing for ${destination}`).toBeVisible();
  }
});

test("unknown navigation hashes recover to Overview", async ({ page }) => {
  await mockApi(page);
  await page.goto("/app#/not-a-real-section");
  await expect(page).toHaveURL(/#\/overview$/);
  await expect(page.getByText(/Unknown page/)).toBeVisible();
  await expect(page.locator("#main-content")).toBeVisible();
});

test("growth goal and reminder forms validate and persist through the API", async ({ page }) => {
  let goalPayload;
  let reminderPayload;
  await mockApi(page);
  await page.route("**/api/v1/resources/goal", async (route) => {
    if (route.request().method() === "POST") {
      goalPayload = route.request().postDataJSON();
      await route.fulfill({ status: 201, contentType: "application/json", body: JSON.stringify({ id: 91, type: "goal", title: goalPayload.title, status: "active", payload: goalPayload.payload }) });
      return;
    }
    await route.fallback();
  });
  await page.route("**/api/v1/resources/reminder", async (route) => {
    if (route.request().method() === "POST") {
      reminderPayload = route.request().postDataJSON();
      await route.fulfill({ status: 201, contentType: "application/json", body: JSON.stringify({ id: 92, type: "reminder", title: reminderPayload.title, status: "active", payload: reminderPayload.payload }) });
      return;
    }
    await route.fallback();
  });
  await page.goto("/app#/growth");
  await page.getByLabel("Growth goal title").fill("Ship navigation acceptance");
  await page.getByRole("button", { name: /Save goal/ }).click();
  await expect(page.getByText("Goal saved.")).toBeVisible();
  expect(goalPayload.title).toBe("Ship navigation acceptance");
  await page.getByLabel("Reminder title").fill("Review Workstream 1");
  await page.getByLabel("Reminder due date and time").fill("2026-12-08T09:00");
  await page.getByRole("button", { name: /Schedule reminder/ }).click();
  await expect(page.getByText("Reminder scheduled.")).toBeVisible();
  expect(reminderPayload.title).toBe("Review Workstream 1");
  expect(reminderPayload.payload.due_at).toContain("2026-12-08");
});

test("mission form prevents empty submissions and runs a guided mission", async ({ page }) => {
  let missionPayload;
  let runPayload;
  await mockApi(page);
  await page.route("**/api/v1/missions", async (route) => {
    if (route.request().method() === "POST") {
      missionPayload = route.request().postDataJSON();
      await route.fulfill({ status: 201, contentType: "application/json", body: JSON.stringify({ id: 88, title: missionPayload.title, objective: missionPayload.objective, status: "proposed" }) });
      return;
    }
    await route.fallback();
  });
  await page.route("**/api/v1/missions/88/run", async (route) => {
    runPayload = route.request().postDataJSON();
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ status: "queued" }) });
  });
  await page.goto("/app#/agents");
  const submit = page.getByRole("button", { name: "Generate specialist artifacts" });
  await expect(submit).toBeDisabled();
  await page.getByLabel("Mission title").fill("Build a release checklist");
  await page.getByLabel("Mission objective").fill("Create a testable release checklist for the current application.");
  await expect(submit).toBeEnabled();
  await submit.click();
  await expect(page.getByText("Mission Build a release checklist: queued")).toBeVisible();
  expect(missionPayload.mode).toBe("guided");
  expect(runPayload).toEqual({});
});

test("3D companion gracefully falls back when WebGL is unavailable", async ({ page }) => {
  await mockApi(page);
  await page.addInitScript(() => {
    const original = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function (type, ...args) {
      if (typeof type === "string" && /webgl/i.test(type)) return null;
      return original.call(this, type, ...args);
    };
  });
  await page.goto("/app#/engineering-arena");
  await expect(page.locator("#main-content")).toBeVisible();
  await expect(page.locator(".app-error-fallback")).toHaveCount(0);
  await expect(page.getByRole("img", { name: /3D companion preview unavailable/ })).toBeVisible();
});



test("growth insights show observed activity without unvalidated predictions", async ({ page }) => {
  await mockApi(page);
  await page.goto("/app#/growth");
  await expect(page.getByText("LONGITUDINAL SIGNALS · LAST 14 DAYS")).toBeVisible();
  await expect(page.getByText("activity trend")).toBeVisible();
  await expect(page.getByText(/Predictive growth forecasts are disabled/)).toBeVisible();
  await expect(page.getByText("7-day estimate")).toHaveCount(0);
});



test("Daily OS exposes retention, scoped export and confirmed erasure controls", async ({ page }) => {
  let retentionPayload;
  let deleteCalls = 0;
  let analyticsEnabled = false;
  let retentionDays = 365;
  await mockApi(page);
  await page.route("**/api/v1/daily-os/consent", async (route) => {
    if (route.request().method() === "PUT") {
      retentionPayload = route.request().postDataJSON();
      analyticsEnabled = retentionPayload.analytics_enabled;
      retentionDays = retentionPayload.retention_days;
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ ...retentionPayload, explicit_consent_required: true }) });
      return;
    }
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ analytics_enabled: analyticsEnabled, retention_days: retentionDays, explicit_consent_required: true }) });
  });
  await page.route("**/api/v1/daily-os/export", async (route) => {
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({
      export_type: "daily_os_learner_data", scope: ["learner profile", "learner-authored goals"],
      profile: { display_name: "Test Learner" }, goals: [], consent: { analytics_enabled: false },
      activity: [], activity_included: false, limitations: ["Scoped export, not a full account export."],
    }) });
  });
  await page.route("**/api/v1/daily-os/activity", async (route) => {
    if (route.request().method() === "DELETE") {
      deleteCalls += 1;
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ deleted: true, collection_enabled: false }) });
      return;
    }
    await route.fallback();
  });
  page.on("dialog", dialog => dialog.accept());
  await page.goto("/app#/daily-os");
  await expect(page.getByRole("heading", { name: "Behavioural evidence controls" })).toBeVisible();
  await expect(page.getByText("DISABLED", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Enable collection" }).click();
  await expect(page.getByText("OPTED IN", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Disable collection" }).click();
  await expect(page.getByText("DISABLED", { exact: true })).toBeVisible();
  await page.getByLabel("Behavioural data retention period").selectOption("90");
  await page.getByRole("button", { name: "Save retention preference" }).click();
  await expect(page.getByText("Behavioural evidence retention preference saved.")).toBeVisible();
  expect(retentionPayload.retention_days).toBe(90);
  await page.getByRole("button", { name: "Export learner data (JSON)" }).click();
  await expect(page.getByText("Scoped learner-data export prepared.")).toBeVisible();
  await page.getByRole("button", { name: "Erase behavioural activity" }).click();
  await expect(page.getByText("Behavioural activity and derived data erased. Analytics consent is now disabled.")).toBeVisible();
  expect(deleteCalls).toBe(1);
});



test("Billing UI creates ledger entries and advances invoice lifecycle", async ({ page }) => {
  let ledger = [];
  let invoices = [];
  await mockApi(page);
  await page.route("**/api/v1/payments/razorpay/subscriptions", async route => {
    await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
  });
  await page.route("**/api/v1/payments/razorpay/orders", async route => {
    await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
  });
  await page.route("**/api/v1/business/**", async route => {
    const url = new URL(route.request().url());
    const path = url.pathname;
    const method = route.request().method();
    if (path.endsWith("/business/summary")) {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ currencies: [], subscriptions: { active_count: 0, tracked_count: 0 }, disclaimer: "Internal management ledger." }) });
    } else if (path.endsWith("/business/usage")) {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ usage: {} }) });
    } else if (path.endsWith("/business/ledger") && method === "POST") {
      const payload = route.request().postDataJSON();
      ledger = [{ id: 1, ...payload, source: "manual", occurred_at: new Date().toISOString() }, ...ledger];
      await route.fulfill({ status: 201, contentType: "application/json", body: JSON.stringify({ id: 1, ...payload, source: "manual", occurred_at: new Date().toISOString() }) });
    } else if (path.endsWith("/business/ledger")) {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(ledger) });
    } else if (path.endsWith("/business/invoices") && method === "POST") {
      const payload = route.request().postDataJSON();
      const invoice = { id: 91, invoice_number: "INV-TEST-000091", client_name: payload.client_name, currency: payload.currency, items: payload.items, amount_minor: payload.items[0].unit_amount_minor, status: "draft" };
      invoices = [invoice, ...invoices];
      await route.fulfill({ status: 201, contentType: "application/json", body: JSON.stringify(invoice) });
    } else if (path.match(/\/business\/invoices\/\d+\/transition$/)) {
      const payload = route.request().postDataJSON();
      invoices = invoices.map(invoice => invoice.id === 91 ? { ...invoice, status: payload.status } : invoice);
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ id: 91, status: payload.status, idempotent: false }) });
    } else if (path.endsWith("/business/invoices")) {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(invoices) });
    } else {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([]) });
    }
  });
  await page.goto("/app#/billing");
  await expect(page.getByRole("heading", { name: "Financial overview" })).toBeVisible();
  await page.getByPlaceholder("Amount in INR").nth(0).fill("1250");
  await page.getByRole("textbox", { name: "Description", exact: true }).fill("Stage 5 test revenue");
  await page.getByRole("button", { name: "Save ledger entry" }).click();
  await expect(page.getByText("Stage 5 test revenue")).toBeVisible();
  expect(ledger[0].amount_minor).toBe(125000);
  await page.getByPlaceholder("Client name").fill("Acceptance Client");
  await page.getByPlaceholder("Line item description").fill("Implementation milestone");
  await page.getByPlaceholder("Amount in INR").nth(1).fill("500");
  await page.getByRole("button", { name: "Create draft invoice" }).click();
  await expect(page.getByText("INV-TEST-000091")).toBeVisible();
  await page.getByRole("button", { name: "Issue" }).click();
  await page.getByRole("button", { name: "Mark paid" }).click();
  await expect(page.getByText(/Acceptance Client · ₹500\.00 · paid/)).toBeVisible();
  expect(invoices[0].status).toBe("paid");
});
