import { expect, test, type Page } from "@playwright/test";

// The server the app calls (EXPO_PUBLIC_API_URL in the app), used here to create a test account.
const API_URL = process.env.E2E_API_URL ?? process.env.EXPO_PUBLIC_API_URL ?? "http://localhost:8000";
const PASSWORD = "e2e-password-1234";

let email: string;

test.beforeAll(async ({ request }) => {
  // A new account for each run, so the tests never depend on a personal account.
  email = `e2e-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@example.com`;
  const response = await request.post(`${API_URL}/auth/register`, { data: { email, password: PASSWORD } });
  expect(response.status(), await response.text()).toBe(201);
});

/**
 * Opens a screen and waits until React has hydrated it: the web build is server-rendered
 * ("output": "server" in app.json), so the page shows up before its buttons react.
 * The theme button is the probe: once a press changes its label, the page is live.
 * A second press puts the theme back.
 */
async function open(page: Page, path: string) {
  await page.goto(path);
  const themeButton = page.getByRole("button", { name: /^Switch to (dark|light) theme$/ });
  await expect(async () => {
    const label = await themeButton.getAttribute("aria-label");
    await themeButton.click({ timeout: 1_000 });
    await expect(themeButton).not.toHaveAttribute("aria-label", label ?? "", { timeout: 500 });
  }).toPass({ timeout: 30_000 });
  await themeButton.click();
}

async function fillLogin(page: Page, userEmail: string, password: string) {
  await open(page, "/login");
  await page.getByTestId("login-email").fill(userEmail);
  await page.getByTestId("login-password").fill(password);
  await page.getByTestId("login-submit").click();
}

test("asks for both fields", async ({ page }) => {
  await open(page, "/login");
  await page.getByTestId("login-submit").click();

  await expect(page.getByText("Enter your email and password.")).toBeVisible();
});

test("refuses a wrong password", async ({ page }) => {
  await fillLogin(page, email, "not-the-password");

  await expect(page.getByText("Incorrect email or password.")).toBeVisible();
  await expect(page).toHaveURL(/\/login$/);
});

test("logs in, then logs out", async ({ page }) => {
  await fillLogin(page, email, PASSWORD);

  await expect(page.getByText(`Logged in as ${email}`)).toBeVisible();
  await expect(page).toHaveURL(/\/home$/);

  await page.getByTestId("home-logout").click();

  await expect(page.getByTestId("login-submit")).toBeVisible();
  await expect(page).toHaveURL(/\/login$/);
});
