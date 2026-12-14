import { test, expect } from "@playwright/test";

test("agent console saves an approval-first plan and executes only after confirmation", async ({ page }) => {
  let plan: any = null;
  const tools = [
    { name: "resource.search", description: "Search local resources.", permission: "read", available_to: ["engineer"] },
    { name: "workspace.create", description: "Create a workspace.", permission: "write", available_to: ["engineer"] },
    { name: "workspace.task.create", description: "Create a workspace task.", permission: "write", available_to: ["engineer"] },
  ];

  await page.route("**/api/v1/agents", async (route) => {\n    await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });\n  });\n\n  await page.route("**/api/v1/agents/**", async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    if (path === "/api/v1/agents/tools" && request.method() === "GET") {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(tools) });
      return;
    }
    if (path === "/api/v1/agents/plans" && request.method() === "GET") {
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(plan ? [plan] : []) });
      return;
    }
    if (path === "/api/v1/agents/plans" && request.method() === "POST") {
      const body = request.postDataJSON();
      plan = {
        id: 42,
        agent_key: body.agent_key,
        objective: body.objective,
        status: "proposed",
        proposal_source: "user-reviewed-plan",
        steps: body.steps.map((step: any, index: number) => ({
          step_id: `step-${index + 1}`,
          tool: step.tool,
          arguments: step.arguments,
          status: "proposed",
          attempts: 0,
          result: null,
          error: null,
        })),
      };
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(plan) });
      return;
    }
    if (path === "/api/v1/agents/plans/42/execute" && request.method() === "POST") {
      expect(request.postDataJSON()).toEqual({ confirm: true });
      plan.status = "completed";
      plan.steps = plan.steps.map((step: any) => ({
        ...step,
        status: "completed",
        attempts: 1,
        result: { id: 7, type: "workspace", title: step.arguments.title, status: "active" },
      }));
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(plan) });
      return;
    }
    await route.fulfill({ status: 404, contentType: "application/json", body: JSON.stringify({ detail: "Not found" }) });
  });

  await page.goto("/#/agents");
  await expect(page.getByRole("heading", { name: "Coordinate work in sequence." })).toBeVisible();
  await page.getByLabel("Allowed tool").selectOption("workspace.create");
  await page.getByLabel("Arguments JSON").fill(JSON.stringify({
    title: "Approved engineering workspace",
    description: "Created through an explicit agent plan.",
  }));
  await page.getByRole("button", { name: "Add tool step" }).click();
  await expect(page.getByText("1 proposed step(s)")).toBeVisible();

  await page.getByRole("button", { name: "Save custom plan for approval" }).click();
  await expect(page.getByRole("heading", { name: "Agent plans" })).toBeVisible();
  await expect(page.getByText("proposed", { exact: true }).first()).toBeVisible();
  await expect(page.getByRole("button", { name: "Confirm and execute" })).toBeVisible();

  page.on("dialog", (dialog) => dialog.accept());
  await page.getByRole("button", { name: "Confirm and execute" }).click();
  await expect(page.getByText("completed", { exact: true }).first()).toBeVisible();
  await expect(page.getByText("All approved steps completed and audited.")).toBeVisible();
});
