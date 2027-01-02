import { afterEach, beforeEach, describe, expect, it, jest } from "@jest/globals";

jest.mock("expo-secure-store", () => ({
  getItemAsync: async () => "abc",
  setItemAsync: async () => undefined,
  deleteItemAsync: async () => undefined,
}));

import { setApiUrl } from "@/api/client";
import { setWorkflowOn } from "@/api/workflows";

const originalFetch = globalThis.fetch;

function mockFetch(status: number) {
  const fetchMock = jest.fn(async (_request: Request) => new Response(JSON.stringify({}), { status }));
  globalThis.fetch = fetchMock as unknown as typeof fetch;
  return fetchMock;
}

beforeEach(() => {
  setApiUrl("http://area.test/");
});

afterEach(() => {
  globalThis.fetch = originalFetch;
});

describe("setWorkflowOn", () => {
  it("sends only the switch, so the trigger and the steps are kept", async () => {
    const fetchMock = mockFetch(200);

    await expect(setWorkflowOn(7, false)).resolves.toBe(true);

    expect(fetchMock).toHaveBeenCalledTimes(1);
    const request = fetchMock.mock.calls[0][0];
    expect(request.method).toBe("PATCH");
    expect(request.url).toBe("http://area.test/workflows/7");
    expect(request.headers.get("Authorization")).toBe("Bearer abc");
    expect(await request.json()).toEqual({ enable: false });
  });

  it("answers false when the server refuses", async () => {
    mockFetch(404);

    await expect(setWorkflowOn(7, true)).resolves.toBe(false);
  });

  it("answers false when the server can't be reached", async () => {
    globalThis.fetch = jest.fn(async () => {
      throw new TypeError("Network request failed");
    }) as unknown as typeof fetch;

    await expect(setWorkflowOn(7, true)).resolves.toBe(false);
  });
});
