import { expect, test } from "@playwright/test";

import { createAccount, fillLogin, type Account } from "./helpers";

let account: Account;

test.beforeAll(async ({ request }) => {
  account = await createAccount(request);
});

test("opens the account from the tab bar, then logs out", async ({ page }) => {
  await fillLogin(page, account.email, account.password);
  await expect(page.getByRole("heading", { name: "My automations" })).toBeVisible();

  await page.getByTestId("tab-profile").click();

  await expect(page.getByRole("heading", { name: "Account" })).toBeVisible();
  await expect(page.getByText(account.email)).toBeVisible();

  await page.getByTestId("profile-logout").click();

  await expect(page.getByTestId("login-submit")).toBeVisible();
  await expect(page).toHaveURL(/\/login$/);
});
