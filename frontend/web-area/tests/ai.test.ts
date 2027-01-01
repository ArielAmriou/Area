import { server, reply, requestsSeen } from './helpers/fakeServer'
import { beforeEach, describe, expect, it } from 'vitest'
import { listModels, listProviders } from '../src/api/ai'

beforeEach(() => {
  server.mockReset()
})

describe('listProviders', () => {
  it('answers the providers of the server', async () => {
    server.mockResolvedValue(reply(200, [{ key: 'mistral', name: 'Mistral AI' }]))

    expect(await listProviders()).toEqual([{ key: 'mistral', name: 'Mistral AI' }])
    expect(requestsSeen()).toEqual(['GET /ai/providers'])
  })

  it('answers null on an error or when the server cannot be reached', async () => {
    server.mockResolvedValueOnce(reply(401, { detail: 'Not authenticated' }))
    server.mockRejectedValueOnce(new TypeError('Failed to fetch'))

    expect(await listProviders()).toBeNull()
    expect(await listProviders()).toBeNull()
  })
})

describe('listModels', () => {
  it('answers the models of the provider, with those a free key cannot use', async () => {
    const models = [
      { id: 'small', paid_only: false },
      { id: 'large', paid_only: true },
    ]
    server.mockResolvedValue(reply(200, models))

    expect(await listModels('groq')).toEqual({ ok: true, models })
    expect(requestsSeen()).toEqual(['GET /ai/providers/groq/models'])
  })

  it('answers an empty list as a success', async () => {
    server.mockResolvedValue(reply(200, []))

    expect(await listModels('groq')).toEqual({ ok: true, models: [] })
  })

  it.each([404, 502, 503])('answers the status %i of a refusal', async (status) => {
    server.mockResolvedValue(reply(status, { detail: 'no' }))

    expect(await listModels('groq')).toEqual({ ok: false, status })
  })

  it('answers a null status when the server cannot be reached', async () => {
    server.mockRejectedValue(new TypeError('Failed to fetch'))

    expect(await listModels('groq')).toEqual({ ok: false, status: null })
  })
})
