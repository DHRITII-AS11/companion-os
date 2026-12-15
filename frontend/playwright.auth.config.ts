import { execFileSync } from "node:child_process";
import { resolve } from "node:path";
import { defineConfig, devices } from "@playwright/test";

const masterToken = "M".repeat(48);
const signingSecret = "P".repeat(48);
const backendEnv = { ...process.env, ENVIRONMENT: "test", API_TOKEN: masterToken, PRINCIPAL_TOKEN_SECRET: signingSecret, DATABASE_URL: "sqlite:///./playwright-auth-e2e.db", SCHEDULER_ENABLED: "false" };
process.env.E2E_INITIAL_TOKEN = execFileSync("python", ["-c", "from app.security import issue_principal_token; print(issue_principal_token(\"local\"))"], { cwd: resolve(process.cwd(), "../backend"), env: backendEnv }).toString().trim();

export default defineConfig({
  testDir: "./tests/auth",
  fullyParallel: false,
  reporter: "list",
  timeout: 45_000,
  expect: { timeout: 10_000 },
  use: { baseURL: "http://127.0.0.1:4173", trace: "retain-on-failure", ...devices["Desktop Chrome"] },
  webServer: [
    { command: `cd ../backend && ENVIRONMENT=test API_TOKEN=${masterToken} PRINCIPAL_TOKEN_SECRET=${signingSecret} DATABASE_URL=sqlite:///./playwright-auth-e2e.db SCHEDULER_ENABLED=false python -m uvicorn app.main:app --host 127.0.0.1 --port 8000`, url: "http://127.0.0.1:8000/health", reuseExistingServer: !process.env.CI, timeout: 120_000 },
    { command: "npm run dev -- --host 127.0.0.1 --port 4173 --strictPort", url: "http://127.0.0.1:4173", reuseExistingServer: !process.env.CI, timeout: 30_000 },
  ],
});