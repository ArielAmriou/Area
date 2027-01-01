import { afterEach, describe, expect, it, vi } from 'vitest'
import type { Run, RunDetail } from '../src/api/automations'
import {
  applyRun,
  createNotices,
  createRunWatcher,
  forgetStep,
  isAbout,
  noMarks,
  startPolling,
  type RunOutcome,
} from '../src/components/builder/runWatch'

const run = (id: number, status: Run['status']): Run => ({
  id,
  workflow_id: 1,
  status,
  trigger: 'hook',
  start_at: '2026-12-01T00:00:00Z',
  end_at: null,
})

const step = (ref: string, status: 'success' | 'failed' | 'skipped') => ({
  id: 1,
  node_ref: ref,
  type: 'ai.generate_text',
  status,
  branch: null,
  output: null,
  error: status === 'failed' ? `${ref} broke` : null,
  start_at: null,
  end_at: null,
})

const detail = (id: number, status: Run['status'], steps: RunDetail['steps']): RunDetail => ({
  ...run(id, status),
  event: {},
  steps,
})

/** A watcher over a history the test changes, with what it reported. */
function watch(details: Record<number, RunDetail['steps']> = {}) {
  const history: { runs: Run[] | null } = { runs: [] }
  const reported: RunOutcome[] = []
  const get = vi.fn(async (id: number) => (details[id] ? detail(id, 'failed', details[id]) : null))
  const watcher = createRunWatcher({
    list: async () => history.runs,
    get,
    onRun: (outcome) => reported.push(outcome),
  })
  return { history, reported, get, watcher, details }
}

describe('createRunWatcher', () => {
  it('stays silent about the runs that ended before the first look', async () => {
    const { history, reported, get, watcher } = watch()
    history.runs = [run(2, 'failed'), run(1, 'dead')]

    await watcher.poll()
    await watcher.poll()

    expect(reported).toEqual([])
    expect(get).not.toHaveBeenCalled()
    expect(watcher.latestId()).toBe(2)
  })

  it('reports a run that was going at the first look once it ends, and only once', async () => {
    const { history, reported, watcher } = watch({ 1: [step('n1', 'success'), step('n2', 'failed'), step('n3', 'skipped')] })
    history.runs = [run(1, 'running')]
    await watcher.poll()
    await watcher.poll()
    expect(reported).toEqual([])

    history.runs = [run(1, 'failed')]
    await watcher.poll()
    await watcher.poll()

    expect(reported).toEqual([
      {
        runId: 1,
        status: 'failed',
        failed: [{ ref: 'n2', type: 'ai.generate_text', error: 'n2 broke' }],
        succeeded: ['n1'],
      },
    ])
  })

  it('reports every run ended between two looks, oldest first, with each failed step', async () => {
    const { history, reported, watcher } = watch({ 1: [step('n1', 'failed'), step('n2', 'failed')], 3: [] })
    await watcher.poll()

    history.runs = [run(3, 'dead'), run(2, 'success'), run(1, 'failed')]
    await watcher.poll()

    expect(reported.map(({ runId, status }) => [runId, status])).toEqual([
      [1, 'failed'],
      [2, 'success'],
      [3, 'dead'],
    ])
    expect(reported[0].failed.map((s) => s.ref)).toEqual(['n1', 'n2'])
  })

  it('tries again when the history or a run cannot be loaded', async () => {
    const { history, reported, watcher, details } = watch()
    history.runs = null
    await watcher.poll()
    history.runs = []
    await watcher.poll()

    history.runs = [run(1, 'failed')]
    await watcher.poll()
    expect(reported).toEqual([])

    details[1] = [step('n1', 'failed')]
    await watcher.poll()
    expect(reported).toHaveLength(1)
  })

  it('shares one request between two calls made at the same time', async () => {
    const list = vi.fn(async () => [])
    const watcher = createRunWatcher({ list, get: async () => null, onRun: () => {} })

    await Promise.all([watcher.poll(), watcher.poll()])

    expect(list).toHaveBeenCalledTimes(1)
  })

  it('reports nothing once stopped, even for a request already sent', async () => {
    const { history, reported, watcher } = watch()
    await watcher.poll()
    history.runs = [run(1, 'success')]

    const pending = watcher.poll()
    watcher.stop()
    await pending

    expect(reported).toEqual([])
  })
})

describe('startPolling', () => {
  afterEach(() => {
    vi.useRealTimers()
  })

  const page = () => Object.assign(new EventTarget(), { hidden: false })

  it('waits for the answer before planning the next poll', async () => {
    vi.useFakeTimers()
    let answer = () => {}
    const poll = vi.fn(() => new Promise<void>((resolve) => (answer = resolve)))
    const stop = startPolling(poll, 1000, page())

    await vi.advanceTimersByTimeAsync(5000)
    expect(poll).toHaveBeenCalledTimes(1)

    answer()
    await vi.advanceTimersByTimeAsync(1000)
    expect(poll).toHaveBeenCalledTimes(2)
    stop()
  })

  it('pauses while the page is hidden, and polls as soon as it shows again', async () => {
    vi.useFakeTimers()
    const shown = page()
    const poll = vi.fn(async () => {})
    const stop = startPolling(poll, 1000, shown)
    await vi.advanceTimersByTimeAsync(0)

    shown.hidden = true
    shown.dispatchEvent(new Event('visibilitychange'))
    await vi.advanceTimersByTimeAsync(5000)
    expect(poll).toHaveBeenCalledTimes(1)

    shown.hidden = false
    shown.dispatchEvent(new Event('visibilitychange'))
    expect(poll).toHaveBeenCalledTimes(2)
    stop()
  })

  it('goes on after a failed poll, and stops for good', async () => {
    vi.useFakeTimers()
    const shown = page()
    const poll = vi.fn(async () => {
      throw new Error('offline')
    })
    const stop = startPolling(poll, 1000, shown)
    await vi.advanceTimersByTimeAsync(1000)
    expect(poll).toHaveBeenCalledTimes(2)

    stop()
    shown.dispatchEvent(new Event('visibilitychange'))
    await vi.advanceTimersByTimeAsync(5000)
    expect(poll).toHaveBeenCalledTimes(2)
  })
})

describe('marks', () => {
  const ai = 'ai.generate_text'
  const failed = (ref: string) => ({ ref, type: ai, error: 'x' })
  const ended = (runId: number, status: RunOutcome['status'], refs: string[] = [], succeeded: string[] = []) => ({
    runId,
    status,
    failed: refs.map(failed),
    succeeded,
  })

  it('outlines each failed step, until a later run succeeds', () => {
    const marks = applyRun(noMarks, ended(1, 'failed', ['n1', 'n2']))
    expect(Object.keys(marks.failed)).toEqual(['n1', 'n2'])

    expect(applyRun(marks, ended(2, 'success')).failed).toEqual({})
  })

  it('clears a step that ran well in a later failed run', () => {
    const marks = applyRun(noMarks, ended(1, 'failed', ['n1']))

    expect(Object.keys(applyRun(marks, ended(2, 'failed', ['n2'], ['n1'])).failed)).toEqual(['n2'])
  })

  it('ignores a slow run that ends after a newer one succeeded', () => {
    const marks = applyRun(noMarks, ended(2, 'success'))

    expect(applyRun(marks, ended(1, 'failed', ['n1'])).failed).toEqual({})
  })

  it('clears an edited step and ignores the runs seen before the edit', () => {
    const marks = forgetStep(applyRun(noMarks, ended(1, 'failed', ['n1'])), 'n1', 2)
    expect(marks.failed).toEqual({})

    expect(applyRun(marks, ended(2, 'failed', ['n1'])).failed).toEqual({})
    expect(Object.keys(applyRun(marks, ended(3, 'failed', ['n1'])).failed)).toEqual(['n1'])
  })

  it('does not take a deleted or reused id for the step that failed', () => {
    const steps = [{ id: 'n1', type: ai }]

    expect(isAbout(noMarks, 1, failed('n1'), steps)).toBe(true)
    expect(isAbout(noMarks, 1, failed('n2'), steps)).toBe(false)
    expect(isAbout(noMarks, 1, failed('n1'), [{ id: 'n1', type: 'logic.if' }])).toBe(false)
    expect(isAbout(forgetStep(noMarks, 'n1', 5), 5, failed('n1'), steps)).toBe(false)
  })
})

describe('createNotices', () => {
  function notices() {
    const open = new Map<string, string>()
    let next = 0
    const tracker = createNotices({
      add: (title) => {
        const key = String(++next)
        open.set(key, title)
        return key
      },
      close: (key) => {
        open.delete(key)
      },
    })
    return { tracker, shown: () => [...open.values()] }
  }
  const ended = (runId: number, status: RunOutcome['status'], succeeded: string[] = []) => ({
    runId,
    status,
    failed: [],
    succeeded,
  })

  it('keeps one notice per step however often it fails, with the newest run', () => {
    const { tracker, shown } = notices()

    for (let runId = 1; runId <= 30; runId++) tracker.show('n1', runId, `n1 in ${runId}`)
    tracker.show('n2', 30, 'n2')
    tracker.show('n1', 5, 'late')

    expect(shown()).toEqual(['n1 in 30', 'n2'])
  })

  it('closes the notices a later successful run makes out of date', () => {
    const { tracker, shown } = notices()
    tracker.show('n1', 2, 'n1')
    tracker.show('n2', 4, 'n2')

    tracker.settle(ended(3, 'success'))

    expect(shown()).toEqual(['n2'])
  })

  it('closes the notice of a step that ran well in a later failed run', () => {
    const { tracker, shown } = notices()
    tracker.show('n1', 1, 'n1')
    tracker.show('n2', 1, 'n2')

    tracker.settle(ended(2, 'failed', ['n1']))

    expect(shown()).toEqual(['n2'])
  })
})
