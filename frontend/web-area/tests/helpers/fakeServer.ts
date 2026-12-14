import { vi } from 'vitest'

/**
 * A fake backend for the API modules. openapi-fetch keeps the `fetch` it finds when the client is
 * created, so import this file before any module of `src/api`: it installs a fetch that forwards
 * every request to `server`.
 */
export const server = vi.fn<(request: Request) => Promise<Response>>()

globalThis.fetch = ((input: RequestInfo | URL, init?: RequestInit) =>
  server(input instanceof Request ? input : new Request(input, init))) as typeof fetch

/** A JSON answer with `status`, or an empty one when `body` is undefined. */
export function reply(status: number, body?: unknown): Response {
  if (body === undefined) return new Response(null, { status })
  return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })
}

/** "METHOD /path" of each request the server received, in order. */
export function requestsSeen(): string[] {
  return server.mock.calls.map(([request]) => `${request.method} ${new URL(request.url).pathname}`)
}

/** The n-th request the server received. */
export function request(n: number): Request {
  return server.mock.calls[n][0]
}
