import { defineConfig, devices } from "@playwright/test";

const APP_URL = process.env.E2E_APP_URL ?? "http://localhost:8081";

/**
 * End-to-end tests on the web version of the app (react-native-web), against a running server.
 * Docs: https://playwright.dev/docs/test-configuration
 */
export default defineConfig({
  testDir: "./e2e",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  reporter: process.env.CI ? "github" : "list",
  use: {
    baseURL: APP_URL,
    trace: "on-first-retry",
  },
  projects: [{ name: "mobile-chromium", use: { ...devices["Pixel 7"] } }],
  // Reuses the Expo server of `docker compose up` (also in CI) when it runs, starts one otherwise.
  webServer: {
    command: "bunx expo start --web --port 8081",
    url: APP_URL,
    reuseExistingServer: true,
    timeout: 180_000,
  },
});
