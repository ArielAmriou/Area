import { afterEach, describe, expect, it, jest } from "@jest/globals";

import { API_URL, getHealth } from "@/api";

const originalFetch = globalThis.fetch;

afterEach(() => {
  globalThis.fetch = originalFetch;
});

function mockFetch(body: unknown, status: number) {
  const fetchMock = jest.fn(async () => new Response(JSON.stringify(body), { status }));
  globalThis.fetch = fetchMock as unknown as typeof fetch;
  return fetchMock;
}

describe("api", () => {
  it("calls the backend health route", async () => {
    const fetchMock = mockFetch({ status: "ok", database: "ok" }, 200);

    await expect(getHealth()).resolves.toEqual({ status: "ok", database: "ok" });
    expect((fetchMock.mock.calls[0] as unknown[])[0]).toBe(`${API_URL}/health`);
  });

  it("throws when the backend answers with an error", async () => {
    mockFetch({}, 503);

    await expect(getHealth()).rejects.toThrow("GET /health failed: 503");
  });
});
