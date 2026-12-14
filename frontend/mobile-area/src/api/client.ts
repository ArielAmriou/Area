import Constants from "expo-constants";
import createClient, { type Middleware } from "openapi-fetch";

import type { paths } from "./schema";
import { getToken } from "./token";

const metroHost = Constants.expoConfig?.hostUri?.split(":")[0] ?? "localhost";

/** Server used until the person picks another one on the login screen. */
export const DEFAULT_API_URL: string = process.env.EXPO_PUBLIC_API_URL ?? `http://${metroHost}:8000`;

let apiUrl = DEFAULT_API_URL;

export function getApiUrl(): string {
  return apiUrl;
}

export function setApiUrl(url: string): void {
  apiUrl = url.trim().replace(/\/+$/, "");
}

// The mobile app sends the token from /auth/login as a Bearer header (the web app uses a cookie).
const bearerAuth: Middleware = {
  async onRequest({ request }) {
    const token = await getToken();
    if (token !== null) {
      request.headers.set("Authorization", `Bearer ${token}`);
    }
    return request;
  },
};

/**
 * Client typed from the server's OpenAPI file (regenerate with `bun run generate:api`).
 * The server can change at run time, so every call passes `baseUrl: getApiUrl()`.
 */
// fetch is looked up on each call (not once at import), so tests can replace it.
export const client = createClient<paths>({ fetch: (request) => globalThis.fetch(request) });
client.use(bearerAuth);
