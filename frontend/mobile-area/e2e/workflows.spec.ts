import { expect, test } from "@playwright/test";

import { API_URL, apiToken, createAccount, fillLogin, type Account } from "./helpers";

let account: Account;
let token: string;

test.beforeAll(async ({ request }) => {
  account = await createAccount(request);
  // Automations are created on the web client: here, straight through the API.
  token = await apiToken(request, account);
  const response = await request.post(`${API_URL}/workflows/`, {
    data: { name: "Mail alert" },
    headers: { Authorization: `Bearer ${token}` },
  });
  expect(response.status(), await response.text()).toBe(201);
});

test("lists the automations and turns one off and on", async ({ page, request }) => {
  await fillLogin(page, account.email, account.password);
  const mailAlert = page.getByRole("switch", { name: "Mail alert" });
  await expect(mailAlert).toBeVisible();
  const wasOn = (await mailAlert.getAttribute("aria-checked")) === "true";

  await mailAlert.click();

  await expect(page.getByText(`"Mail alert" turned ${wasOn ? "off" : "on"}.`)).toBeVisible();
  await expect(mailAlert).toHaveAttribute("aria-checked", String(!wasOn));

  // Saved on the server. (Reloading would log out: on web the token only lives in memory.)
  const response = await request.get(`${API_URL}/workflows/`, { headers: { Authorization: `Bearer ${token}` } });
  expect(await response.json()).toEqual([expect.objectContaining({ name: "Mail alert", enable: !wasOn })]);

  await page.getByRole("button", { name: "Undo" }).click();

  await expect(page.getByText(`"Mail alert" turned ${wasOn ? "on" : "off"}.`)).toBeVisible();
  await expect(mailAlert).toHaveAttribute("aria-checked", String(wasOn));
});
