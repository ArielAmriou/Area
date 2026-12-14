import { client, getApiUrl } from "./client";
import type { components } from "./schema";
import { deleteToken, setToken } from "./token";

export type User = components["schemas"]["UserRead"];

/**
 * HTTP status of the answer: 200 on success, 401 for a wrong email or password.
 * On success the token is kept in secure storage. Throws only when the server can't be reached.
 */
export async function login(email: string, password: string): Promise<number> {
  const { data, response } = await client.POST("/auth/login", {
    baseUrl: getApiUrl(),
    // OAuth2 password form: the "username" field holds the email.
    body: { username: email, password, scope: "" },
    bodySerializer: (body) => new URLSearchParams({ username: body.username, password: body.password }).toString(),
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
  });
  if (data) {
    await setToken(data.access_token);
  }
  return response.status;
}

/** The signed-in user, or null when there is no valid token. Throws when the server can't be reached. */
export async function getMe(): Promise<User | null> {
  const { data } = await client.GET("/users/me", { baseUrl: getApiUrl() });
  return data ?? null;
}

/** The server can't revoke the token: forgetting it is what logs the app out. */
export async function logout(): Promise<void> {
  await deleteToken();
}
