import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./tests/e2e",
  testMatch: "**/ws01-companion-glb.spec.ts",
  fullyParallel: false,
  workers: 1,
  reporter: "list",
  timeout: 45_000,
  expect: { timeout: 10_000 },
  use: {
    baseURL: "http://127.0.0.1:4173",
    trace: "retain-on-failure",
  },
  projects: [
    {
      name: "chromium-swiftshader",
      use: {
        ...devices["Desktop Chrome"],
        launchOptions: {
          args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"],
        },
      },
    },
    { name: "firefox", use: { browserName: "firefox", viewport: { width: 1280, height: 720 } } },
    { name: "webkit", use: { ...devices["Desktop Safari"] } },
    { name: "android-chromium-emulated", use: { ...devices["Pixel 7"] } },
    { name: "ios-webkit-emulated", use: { ...devices["iPhone 13"] } },
  ],
  webServer: [
    {
      command: "cd ../backend && ENVIRONMENT=test DATABASE_URL=sqlite:///./playwright-e2e.db RATE_LIMIT_REQUESTS=10000 RATE_LIMIT_WINDOW_SECONDS=60 SCHEDULER_ENABLED=false python -m uvicorn app.main:app --host 127.0.0.1 --port 8000",
      url: "http://127.0.0.1:8000/health",
      reuseExistingServer: !process.env.CI,
      timeout: 120_000,
    },
    {
      command: "VITE_AUTH_BYPASS=true npm run dev -- --host 127.0.0.1 --port 4173 --strictPort",
      url: "http://127.0.0.1:4173",
      reuseExistingServer: !process.env.CI,
      timeout: 30_000,
    },
  ],
});
