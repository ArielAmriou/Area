import { describe, expect, it, vi } from 'vitest'
import { API_URL, client } from '../src/api/client'

/** A fetch that answers `body` with `status`, to pass to one request of the client. */
function fakeFetch(status: number, body: unknown) {
  return vi.fn().mockResolvedValue(
    new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } }),
  )
}

describe('api client', () => {
  it('calls the backend health route with the session cookie', async () => {
    const fetchMock = fakeFetch(200, { status: 'ok', database: 'ok' })

    const { data } = await client.GET('/health', { fetch: fetchMock })

    expect(data).toEqual({ status: 'ok', database: 'ok' })
    const request = fetchMock.mock.calls[0][0] as Request
    expect(request.url).toBe(`${API_URL}/health`)
    expect(request.credentials).toBe('include')
  })

  it('gives no data when the backend answers with an error', async () => {
    const { data, response } = await client.GET('/health', { fetch: fakeFetch(503, {}) })

    expect(data).toBeUndefined()
    expect(response.status).toBe(503)
  })
})
