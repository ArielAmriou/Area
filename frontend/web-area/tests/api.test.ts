import { afterEach, describe, expect, it, vi } from 'vitest'
import { API_URL, getHealth } from '../src/api'

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('api', () => {
  it('calls the backend health route with the session cookie', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ status: 'ok', database: 'ok' }), { status: 200 }),
    )
    vi.stubGlobal('fetch', fetchMock)

    await expect(getHealth()).resolves.toEqual({ status: 'ok', database: 'ok' })
    expect(fetchMock.mock.calls[0][0]).toBe(`${API_URL}/health`)
    expect(fetchMock.mock.calls[0][1].credentials).toBe('include')
  })

  it('throws when the backend answers with an error', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('{}', { status: 503 })))

    await expect(getHealth()).rejects.toThrow('GET /health failed: 503')
  })
})
