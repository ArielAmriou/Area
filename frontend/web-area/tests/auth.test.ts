import { server, reply, request, requestsSeen } from './helpers/fakeServer'
import { beforeEach, describe, expect, it } from 'vitest'
import { deleteAccount, login, register } from '../src/api/auth'

beforeEach(() => {
  server.mockReset()
})

describe('login', () => {
  it('sends the email as the username of an OAuth2 password form', async () => {
    server.mockResolvedValue(reply(200, { access_token: 'x', token_type: 'bearer' }))

    const status = await login('ada@example.com', 'secret pass')

    expect(status).toBe(200)
    expect(requestsSeen()).toEqual(['POST /auth/login'])
    expect(request(0).headers.get('Content-Type')).toBe('application/x-www-form-urlencoded')
    const form = new URLSearchParams(await request(0).text())
    expect(form.get('username')).toBe('ada@example.com')
    expect(form.get('password')).toBe('secret pass')
  })

  it('answers the status of a refused login', async () => {
    server.mockResolvedValue(reply(401, { detail: 'Bad credentials' }))

    expect(await login('ada@example.com', 'wrong')).toBe(401)
  })

  it('throws when the server cannot be reached', async () => {
    server.mockRejectedValue(new TypeError('Failed to fetch'))

    await expect(login('ada@example.com', 'secret')).rejects.toThrow()
  })
})

describe('register', () => {
  it('sends the email and password as JSON and answers the status', async () => {
    server.mockResolvedValue(reply(201, { id: 1, email: 'ada@example.com' }))

    const status = await register('ada@example.com', 'secret')

    expect(status).toBe(201)
    expect(await request(0).json()).toEqual({ email: 'ada@example.com', password: 'secret' })
  })

  it('answers the status when the email is taken', async () => {
    server.mockResolvedValue(reply(409, { detail: 'Email already registered' }))

    expect(await register('ada@example.com', 'secret')).toBe(409)
  })
})

describe('deleteAccount', () => {
  it('logs out after deleting the account', async () => {
    server.mockResolvedValueOnce(reply(204)).mockResolvedValueOnce(reply(204))

    expect(await deleteAccount()).toBe(204)
    expect(requestsSeen()).toEqual(['DELETE /users/me', 'POST /auth/logout'])
  })

  it('stays logged in when the deletion fails', async () => {
    server.mockResolvedValue(reply(500, { detail: 'oops' }))

    expect(await deleteAccount()).toBe(500)
    expect(requestsSeen()).toEqual(['DELETE /users/me'])
  })
})
