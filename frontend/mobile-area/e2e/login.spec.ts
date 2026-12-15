import { expect, test } from "@playwright/test";

import { createAccount, fillLogin, openLogin, type Account } from "./helpers";

let account: Account;

test.beforeAll(async ({ request }) => {
  account = await createAccount(request);
});

test("asks for both fields", async ({ page }) => {
  await openLogin(page);
  await page.getByTestId("login-submit").click();

  await expect(page.getByText("Enter your email and password.")).toBeVisible();
});

test("refuses a wrong password", async ({ page }) => {
  await fillLogin(page, account.email, "not-the-password");

  await expect(page.getByText("Incorrect email or password.")).toBeVisible();
  await expect(page).toHaveURL(/\/login$/);
});

test("logs in and opens the automations", async ({ page }) => {
  await fillLogin(page, account.email, account.password);

  await expect(page.getByRole("heading", { name: "My automations" })).toBeVisible();
  await expect(page).toHaveURL(/\/workflows$/);
});
