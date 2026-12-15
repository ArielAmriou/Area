import { expect, type APIRequestContext, type Page } from "@playwright/test";

// The server the app calls (EXPO_PUBLIC_API_URL in the app), used here to prepare test data.
export const API_URL = process.env.E2E_API_URL ?? process.env.EXPO_PUBLIC_API_URL ?? "http://localhost:8000";

export type Account = { email: string; password: string };

/** A new account for each run, so the tests never depend on a personal account. */
export async function createAccount(request: APIRequestContext): Promise<Account> {
  const account = {
    email: `e2e-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@example.com`,
    password: "e2e-password-1234",
  };
  const response = await request.post(`${API_URL}/auth/register`, { data: account });
  expect(response.status(), await response.text()).toBe(201);
  return account;
}

/** The Bearer token of an account, to call the API directly. */
export async function apiToken(request: APIRequestContext, account: Account): Promise<string> {
  const response = await request.post(`${API_URL}/auth/login`, {
    form: { username: account.email, password: account.password },
  });
  expect(response.status(), await response.text()).toBe(200);
  return ((await response.json()) as { access_token: string }).access_token;
}

/**
 * Opens the login screen and waits until React has hydrated it: the web build is server-rendered
 * ("output": "server" in app.json), so the page shows up before its buttons react.
 * The server "Edit" button is the probe: once a press turns it into "Done", the page is live.
 * Pressing "Done" closes the field again.
 */
export async function openLogin(page: Page) {
  await page.goto("/login");
  const done = page.getByRole("button", { name: "Done" });
  await expect(async () => {
    // A press made before hydration can still land late: then "Done" is already there.
    if (await done.isVisible()) return;
    await page.getByRole("button", { name: "Edit" }).click({ timeout: 1_000 });
    await expect(done).toBeVisible({ timeout: 500 });
  }).toPass({ timeout: 30_000 });
  await done.click();
}

export async function fillLogin(page: Page, email: string, password: string) {
  await openLogin(page);
  await page.getByTestId("login-email").fill(email);
  await page.getByTestId("login-password").fill(password);
  await page.getByTestId("login-submit").click();
}
