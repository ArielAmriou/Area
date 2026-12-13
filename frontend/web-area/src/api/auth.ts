import { client } from "./client";

/**
 * HTTP status of the answer: 200 / 201 on success. Throws only when the server can't be reached.
 * On success the server sets the session cookie itself.
 */
export async function login(email: string, password: string): Promise<number> {
  const { response } = await client.POST("/auth/login", {
    // OAuth2 password form: the "username" field holds the email.
    body: { username: email, password, scope: "" },
    bodySerializer: (body) => new URLSearchParams({ username: body.username, password: body.password }),
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
  });
  return response.status;
}

export async function register(email: string, password: string): Promise<number> {
  const { response } = await client.POST("/auth/register", { body: { email, password } });
  return response.status;
}

export async function logout(): Promise<void> {
  await client.POST("/auth/logout");
}
