import { afterEach, beforeEach, describe, expect, it, jest } from "@jest/globals";

const mockStore = new Map<string, string>();

jest.mock("expo-secure-store", () => ({
  getItemAsync: async (key: string) => mockStore.get(key) ?? null,
  setItemAsync: async (key: string, value: string) => {
    mockStore.set(key, value);
  },
  deleteItemAsync: async (key: string) => {
    mockStore.delete(key);
  },
}));

import { getMe, login, logout } from "@/api/auth";
import { setApiUrl } from "@/api/client";
import { getToken } from "@/api/token";

const originalFetch = globalThis.fetch;

function mockFetch(body: unknown, status: number) {
  const fetchMock = jest.fn(async (_request: Request) => new Response(JSON.stringify(body), { status }));
  globalThis.fetch = fetchMock as unknown as typeof fetch;
  return fetchMock;
}

beforeEach(() => {
  mockStore.clear();
  setApiUrl("http://area.test/");
});

afterEach(() => {
  globalThis.fetch = originalFetch;
});

describe("login", () => {
  it("posts the OAuth2 form to the chosen server and keeps the token", async () => {
    const fetchMock = mockFetch({ access_token: "abc", token_type: "bearer" }, 200);

    await expect(login("camille@example.com", "secret")).resolves.toBe(200);

    const request = fetchMock.mock.calls[0][0];
    expect(request.url).toBe("http://area.test/auth/login");
    expect(await request.text()).toBe("username=camille%40example.com&password=secret");
    await expect(getToken()).resolves.toBe("abc");
  });

  it("keeps no token when the password is wrong", async () => {
    mockFetch({ detail: "Incorrect email or password" }, 401);

    await expect(login("camille@example.com", "wrong")).resolves.toBe(401);
    await expect(getToken()).resolves.toBeNull();
  });
});

describe("getMe", () => {
  it("sends the stored token as a Bearer header", async () => {
    mockStore.set("area.access-token", "abc");
    const fetchMock = mockFetch({ id: 1, email: "camille@example.com", is_active: true }, 200);

    await expect(getMe()).resolves.toMatchObject({ email: "camille@example.com" });
    expect(fetchMock.mock.calls[0][0].headers.get("Authorization")).toBe("Bearer abc");
  });

  it("answers null without a valid token", async () => {
    mockFetch({ detail: "Not authenticated" }, 401);

    await expect(getMe()).resolves.toBeNull();
  });
});

describe("logout", () => {
  it("forgets the token", async () => {
    mockStore.set("area.access-token", "abc");

    await logout();

    await expect(getToken()).resolves.toBeNull();
  });
});
