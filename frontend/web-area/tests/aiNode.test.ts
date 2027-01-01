import { describe, expect, it } from 'vitest'
import { insertAt, modelOptions, placeholderOptions } from '../src/components/builder/aiNode'
import { stepOrder, type Tree } from '../src/components/builder/tree'

/** A chain of steps under the trigger, one type per step: n1, n2... */
function chain(...types: string[]): Tree {
  const steps = types.map((type, i) => ({ id: `n${i + 1}`, type, params: {} }))
  const edges = steps.map((step, i) => ({ source: i === 0 ? 'trigger' : `n${i}`, target: step.id, branch: 'out' }))
  return { steps, edges }
}

/** The tokens offered to the last step of the tree. */
function tokens(tree: Tree, trigger = '') {
  const numbers = new Map(stepOrder(tree.edges).map((id, i) => [id, i + 2]))
  return placeholderOptions(tree, tree.steps.at(-1)!.id, trigger, numbers).map((option) => option.token)
}

const ai = 'ai.generate_text'

describe('placeholderOptions', () => {
  it('offers nothing right after a trigger that gives nothing known', () => {
    expect(tokens(chain(ai))).toEqual([])
  })

  it('offers the timer fields, and no previous step, right after a timer', () => {
    expect(tokens(chain(ai), 'timer.every')).toEqual([
      '{{trigger.date}}',
      '{{trigger.hour}}',
      '{{trigger.minute}}',
      '{{trigger.weekday}}',
      '{{trigger.fired_at}}',
    ])
  })

  it('names every step by its id, and offers the whole output of the parent only', () => {
    expect(tokens(chain(ai, ai, ai))).toEqual(['{{nodes.n2.text}}', '{{previous_node}}', '{{nodes.n1.text}}'])
  })

  it('numbers each value with the step it comes from', () => {
    const numbers = new Map([['n1', 2], ['n2', 3], ['n3', 4]])

    const options = placeholderOptions(chain(ai, 'telegram.send_message', ai), 'n3', '', numbers)

    expect(options.map(({ field, step }) => [field, step])).toEqual([
      ['message_id', 3],
      ['all', 3],
      ['text', 2],
    ])
  })

  it('offers nothing of a parent with an empty output, but keeps the steps above it', () => {
    expect(tokens(chain(ai, 'discord.post_message', ai))).toEqual(['{{nodes.n1.text}}'])
  })

  it('reads through a condition, which passes its input on', () => {
    expect(tokens(chain(ai, 'logic.if', ai))).toEqual(['{{nodes.n1.text}}', '{{previous_node}}'])
    expect(tokens(chain('logic.if', ai))).toEqual([])
  })

  it('ignores the steps of another branch and the step itself', () => {
    const tree: Tree = {
      steps: [
        { id: 'n1', type: ai, params: {} },
        { id: 'n2', type: ai, params: {} },
      ],
      edges: [
        { source: 'trigger', target: 'n1', branch: 'out' },
        { source: 'trigger', target: 'n2', branch: 'out' },
      ],
    }

    expect(tokens(tree)).toEqual([])
  })
})

describe('insertAt', () => {
  it('puts the token at the caret, in the middle of a sentence', () => {
    expect(insertAt('Sum up  please', '{{previous.text}}', 7, 7, 100)).toEqual({
      text: 'Sum up {{previous.text}} please',
      caret: 24,
    })
  })

  it('replaces the selection', () => {
    expect(insertAt('Read THIS now', 'X', 5, 9, 100)).toEqual({ text: 'Read X now', caret: 6 })
  })

  it('accepts a text of exactly the longest length, and refuses a longer one', () => {
    expect(insertAt('ab', 'cd', 2, 2, 4)).toEqual({ text: 'abcd', caret: 4 })
    expect(insertAt('ab', 'cde', 2, 2, 4)).toBeNull()
  })
})

describe('modelOptions', () => {
  it('keeps a saved model the provider no longer lists', () => {
    expect(modelOptions(['a', 'b'], 'old')).toEqual(['old', 'a', 'b'])
    expect(modelOptions([], 'old')).toEqual(['old'])
  })

  it('does not repeat a listed model, nor add a missing choice', () => {
    expect(modelOptions(['a', 'b'], 'b')).toEqual(['a', 'b'])
    expect(modelOptions(['a'], undefined)).toEqual(['a'])
  })
})
