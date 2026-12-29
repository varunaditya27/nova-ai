import { defineConfig, devices } from "@playwright/test";

/**
 * End-to-end tests: the built web app, talking to the real backend with a scripted model and a few
 * weeks of history (tests/app/server.py). Nothing else needs to be running.
 *
 *   npm run build && npm run test:e2e
 *
 * PYTHON names an interpreter with the backend installed; PW_CHROMIUM a specific browser binary.
 */
const WEB = "http://localhost:3191";
const API_PORT = "8191";

export default defineConfig({
  testDir: "./e2e",
  timeout: 45_000,
  expect: { timeout: 10_000 },
  fullyParallel: false,
  workers: 1, // one person, one conversation
  reporter: "line",
  use: { baseURL: WEB, trace: "retain-on-failure", timezoneId: "Asia/Kolkata" },
  projects: [
    {
      name: "chromium",
      use: {
        ...devices["Desktop Chrome"],
        launchOptions: process.env.PW_CHROMIUM
          ? { executablePath: process.env.PW_CHROMIUM, args: ["--no-sandbox"] }
          : {},
      },
    },
  ],
  webServer: [
    {
      command: `${process.env.PYTHON ?? "python"} -m tests.app.server`,
      cwd: "..",
      env: { PORT: API_PORT },
      url: `http://127.0.0.1:${API_PORT}/health`,
      timeout: 60_000,
    },
    {
      command: "npm run start",
      env: { PORT: "3191", HOSTNAME: "127.0.0.1", NOVA_API_URL: `http://127.0.0.1:${API_PORT}` },
      url: WEB,
      timeout: 60_000,
    },
  ],
});
