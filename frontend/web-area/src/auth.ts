import { client } from "./api";
import { saveToken } from "./session";

/** HTTP status of the answer: 200 / 201 on success. Throws only when the server can't be reached. */
export async function login(email: string, password: string): Promise<number> {
  const { data, response } = await client.POST("/auth/login", {
    // OAuth2 password form: the "username" field holds the email.
    body: { username: email, password, scope: "" },
    bodySerializer: (body) => new URLSearchParams({ username: body.username, password: body.password }),
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
  });
  if (data) saveToken(data.access_token);
  return response.status;
}

export async function register(email: string, password: string): Promise<number> {
  const { response } = await client.POST("/auth/register", { body: { email, password } });
  return response.status;
}
