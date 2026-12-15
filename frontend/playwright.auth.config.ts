import { execFileSync } from "node:child_process";
import { resolve } from "node:path";
import { defineConfig, devices } from "@playwright/test";

const signingSecret = "companion-ci-signing-secret-2026-unique";
const backendEnv = { ...process.env, ENVIRONMENT: "test", API_TOKEN: masterToken, PRINCIPAL_TOKEN_SECRET: signingSecret, DATABASE_URL: "sqlite:///./playwright-auth-e2e.db", SCHEDULER_ENABLED: "false" };
process.env.E2E_INITIAL_TOKEN = execFileSync("python", ["-c", "from app.security import issue_principal_token; print(issue_principal_token(\"local\"))"], { cwd: resolve(process.cwd(), "../backend"), env: backendEnv }).toString().trim();

export default defineConfig({
  testDir: "./tests/auth",
  fullyParallel: false,
  reporter: "list",
  timeout: 45_000,
  expect: { timeout: 10_000 },
  use: { baseURL: "http://127.0.0.1:4174", trace: "retain-on-failure", ...devices["Desktop Chrome"] },
  webServer: [
    { command: `cd ../backend && ENVIRONMENT=test CORS_ORIGINS=http://127.0.0.1:4174 PRINCIPAL_TOKEN_SECRET=${signingSecret} DATABASE_URL=sqlite:///./playwright-auth-e2e.db SCHEDULER_ENABLED=false python -m uvicorn app.main:app --host 127.0.0.1 --port 8001`, url: "http://127.0.0.1:8001/health", reuseExistingServer: !process.env.CI, timeout: 120_000 },
    { command: "VITE_API_BASE_URL=http://127.0.0.1:8001 npm run dev -- --host 127.0.0.1 --port 4174 --strictPort", url: "http://127.0.0.1:4174", reuseExistingServer: !process.env.CI, timeout: 30_000 },
  ],
});