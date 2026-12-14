import { server, reply } from './helpers/fakeServer'
import { beforeEach, describe, expect, it } from 'vitest'
import { listServices, serviceLook } from '../src/api/services'

beforeEach(() => {
  server.mockReset()
})

describe('serviceLook', () => {
  it('gives the display name and tile of a known service', () => {
    expect(serviceLook('google_drive')).toEqual({ name: 'Google Drive', tile: 'GD' })
    expect(serviceLook('timer')).toEqual({ name: 'Timer', tile: { kind: 'timer' } })
  })

  it('builds a name and an initial for an unknown service', () => {
    expect(serviceLook('github_issues')).toEqual({ name: 'Github issues', tile: 'G' })
  })
})

describe('listServices', () => {
  it('maps the services of about.json with their action and reaction counts', async () => {
    server.mockResolvedValue(
      reply(200, {
        client: { host: '127.0.0.1' },
        server: {
          current_time: 0,
          services: [],
        },
        services: [
          {
            name: 'discord',
            actions: [{ name: 'new_message', description: '' }],
            reactions: [
              { name: 'send_message', description: '' },
              { name: 'add_role', description: '' },
            ],
          },
        ],
      }),
    )

    expect(await listServices()).toEqual([
      { id: 'discord', name: 'Discord', tile: 'D', state: 'builtIn', actionCount: 1, reactionCount: 2 },
    ])
  })

  it('answers null when the server answers with an error', async () => {
    server.mockResolvedValue(reply(500, { detail: 'oops' }))

    expect(await listServices()).toBeNull()
  })

  it('answers null when the server cannot be reached', async () => {
    server.mockRejectedValue(new TypeError('Failed to fetch'))

    expect(await listServices()).toBeNull()
  })
})
