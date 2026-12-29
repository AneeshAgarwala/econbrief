import { defineConfig, devices } from "@playwright/test";

// Their own ports, so that the test never reaches the API or database you work with.
const API_URL = "http://127.0.0.1:8123"; // backend/tests/e2e_server.py
const WEB_URL = "http://127.0.0.1:3123";

/** The end-to-end test of the main user journey (PLAN.md §10), against a production build. */
export default defineConfig({
  testDir: "./e2e",
  testMatch: "**/*.e2e.ts", // Vitest runs *.test.ts
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [["github"], ["html", { open: "never" }]] : "list",
  use: { ...devices["Desktop Chrome"], baseURL: WEB_URL, trace: "retain-on-failure" },
  webServer: [
    {
      command: "uv run python -m tests.e2e_server",
      cwd: "../backend",
      url: `${API_URL}/health`,
      reuseExistingServer: false,
      timeout: 60_000,
    },
    {
      command: "pnpm build && pnpm start --hostname 127.0.0.1 --port 3123",
      url: WEB_URL,
      env: { NEXT_PUBLIC_API_URL: API_URL },
      reuseExistingServer: false,
      timeout: 180_000,
    },
  ],
});
