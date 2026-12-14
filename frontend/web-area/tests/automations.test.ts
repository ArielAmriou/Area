import { server, reply, request, requestsSeen } from './helpers/fakeServer'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import {
  getWorkflow,
  listWorkflows,
  saveWorkflow,
  setWorkflowOn,
  toAutomation,
  type ReactionNode,
  type WorkflowFull,
} from '../src/api/automations'

const reaction = { reaction_name: 'send_message', params: { text: 'hi' } } as unknown as ReactionNode

const workflow: WorkflowFull = {
  id: 7,
  name: 'Morning reminder',
  enable: false,
  created_at: '2026-12-01T08:00:00Z',
  updated_at: '2026-12-11T08:00:00Z',
  action: null,
  reactions: [reaction],
}

beforeEach(() => {
  server.mockReset()
})

describe('toAutomation', () => {
  afterEach(() => {
    vi.useRealTimers()
  })

  it('turns a workflow into a row with its switch and last update', () => {
    vi.useFakeTimers({ now: new Date('2026-12-14T08:00:00Z') })

    expect(toAutomation(workflow)).toEqual({
      id: '7',
      name: 'Morning reminder',
      steps: [],
      isOn: false,
      detail: 'updated 3 days ago',
    })
  })

  it('says "now" for a workflow updated less than a minute ago', () => {
    vi.useFakeTimers({ now: new Date('2026-12-11T08:00:30Z') })

    expect(toAutomation(workflow).detail).toBe('updated now')
  })
})

describe('listWorkflows', () => {
  it('answers null when the server cannot be reached', async () => {
    server.mockRejectedValue(new TypeError('Failed to fetch'))

    expect(await listWorkflows()).toBeNull()
  })
})

describe('getWorkflow', () => {
  it('answers the workflow', async () => {
    server.mockResolvedValue(reply(200, workflow))

    expect(await getWorkflow(7)).toEqual(workflow)
    expect(requestsSeen()).toEqual(['GET /workflows/7'])
  })

  it('answers undefined when the account has no such workflow', async () => {
    server.mockResolvedValue(reply(404, { detail: 'Not found' }))

    expect(await getWorkflow(7)).toBeUndefined()
  })

  it('answers null on another error, to tell it apart from a missing workflow', async () => {
    server.mockResolvedValue(reply(500, { detail: 'oops' }))

    expect(await getWorkflow(7)).toBeNull()
  })

  it('answers null when the server cannot be reached', async () => {
    server.mockRejectedValue(new TypeError('Failed to fetch'))

    expect(await getWorkflow(7)).toBeNull()
  })
})

describe('saveWorkflow', () => {
  const update = { name: 'Morning reminder', enable: true, reactions: [reaction] }

  it('answers the saved workflow', async () => {
    server.mockResolvedValue(reply(200, { ...workflow, enable: true }))

    expect(await saveWorkflow(7, update)).toEqual({ ok: true, workflow: { ...workflow, enable: true } })
    expect(requestsSeen()).toEqual(['PUT /workflows/7'])
    expect(await request(0).json()).toEqual(update)
  })

  it('points to the trigger when the server refuses the action', async () => {
    server.mockResolvedValue(
      reply(422, { detail: [{ loc: ['body', 'action', 'params', 'hour'], msg: 'Field required' }] }),
    )

    expect(await saveWorkflow(7, update)).toEqual({
      ok: false,
      status: 422,
      message: 'Field required',
      step: 'action',
    })
  })

  it('points to the refused REAction by its index', async () => {
    server.mockResolvedValue(
      reply(422, { detail: [{ loc: ['body', 'reactions', 2, 'params'], msg: 'Invalid params' }] }),
    )

    expect(await saveWorkflow(7, update)).toMatchObject({ ok: false, step: 2, message: 'Invalid params' })
  })

  it('points to no step when the error is not about one', async () => {
    server.mockResolvedValue(reply(404, { detail: 'Workflow not found' }))

    expect(await saveWorkflow(7, update)).toEqual({
      ok: false,
      status: 404,
      message: undefined,
      step: undefined,
    })
  })
})

describe('setWorkflowOn', () => {
  it('sends back the saved REActions and leaves the trigger out, so it is kept', async () => {
    server.mockResolvedValueOnce(reply(200, workflow)).mockResolvedValueOnce(reply(200, { ...workflow, enable: true }))

    expect(await setWorkflowOn(7, true)).toBe(true)
    expect(requestsSeen()).toEqual(['GET /workflows/7', 'PUT /workflows/7'])
    const body = await request(1).json()
    expect(body).toEqual({ name: 'Morning reminder', enable: true, reactions: [reaction] })
    expect(body).not.toHaveProperty('action')
  })

  it('answers false without saving when the workflow cannot be read', async () => {
    server.mockResolvedValue(reply(404, { detail: 'Not found' }))

    expect(await setWorkflowOn(7, true)).toBe(false)
    expect(requestsSeen()).toEqual(['GET /workflows/7'])
  })

  it('answers false when the server refuses the change', async () => {
    server.mockResolvedValueOnce(reply(200, workflow)).mockResolvedValueOnce(reply(500, { detail: 'oops' }))

    expect(await setWorkflowOn(7, true)).toBe(false)
  })

  it('answers false when the server goes away while saving', async () => {
    server.mockResolvedValueOnce(reply(200, workflow)).mockRejectedValueOnce(new TypeError('Failed to fetch'))

    expect(await setWorkflowOn(7, true)).toBe(false)
  })
})
