import { describe, expect, it } from 'vitest'
import {
  addParallelStep,
  childrenOf,
  deleteStep,
  insertStep,
  newStepId,
  stepOrder,
  updateStep,
  type Tree,
} from '../src/components/builder/tree'

const step = (id: string, type = 'discord.post_message') => ({ id, type, params: {} })

/** trigger -> n1 -> n2 */
const chain: Tree = {
  steps: [step('n1'), step('n2')],
  edges: [
    { source: 'trigger', target: 'n1', branch: 'out' },
    { source: 'n1', target: 'n2', branch: 'out' },
  ],
}

describe('newStepId', () => {
  it('takes the next free number', () => {
    expect(newStepId([])).toBe('n1')
    expect(newStepId([step('n1'), step('n7'), step('8f1c-uuid')])).toBe('n8')
  })
})

describe('insertStep', () => {
  it('puts the new step between the branch and the steps that hung from it', () => {
    const tree = insertStep(chain, 'n1', 'out', step('n3', ''))

    expect(childrenOf(tree.edges, 'n1', 'out')).toEqual(['n3'])
    expect(childrenOf(tree.edges, 'n3', 'out')).toEqual(['n2'])
    expect(stepOrder(tree.edges)).toEqual(['n1', 'n3', 'n2'])
  })

  it('adds the first step after the trigger', () => {
    const tree = insertStep({ steps: [], edges: [] }, 'trigger', 'out', step('n1', ''))

    expect(tree.edges).toEqual([{ source: 'trigger', target: 'n1', branch: 'out' }])
  })
})

describe('addParallelStep', () => {
  it('adds a step next to the ones already on the branch', () => {
    const tree = addParallelStep(chain, 'n1', 'out', step('n3', ''))

    expect(childrenOf(tree.edges, 'n1', 'out')).toEqual(['n2', 'n3'])
  })
})

describe('deleteStep', () => {
  it('moves the steps below up to where the deleted step hung', () => {
    const tree = deleteStep(chain, 'n1')

    expect(tree.steps.map((s) => s.id)).toEqual(['n2'])
    expect(tree.edges).toEqual([{ source: 'trigger', target: 'n2', branch: 'out' }])
  })

  it('keeps the branch the deleted step hung from', () => {
    const tree: Tree = {
      steps: [step('if', 'logic.if'), step('n1'), step('n2')],
      edges: [
        { source: 'trigger', target: 'if', branch: 'out' },
        { source: 'if', target: 'n1', branch: 'true' },
        { source: 'n1', target: 'n2', branch: 'out' },
      ],
    }

    expect(childrenOf(deleteStep(tree, 'n1').edges, 'if', 'true')).toEqual(['n2'])
  })
})

describe('updateStep', () => {
  it('moves the steps below to the first branch of the new type', () => {
    const tree = updateStep(chain, step('n1', 'logic.if'), ['true'])

    expect(tree.steps[0].type).toBe('logic.if')
    expect(childrenOf(tree.edges, 'n1', 'true')).toEqual(['n2'])
  })

  it('keeps the branches the new type still has', () => {
    expect(updateStep(chain, { ...step('n1'), params: { content: 'hi' } }, ['out']).edges).toEqual(chain.edges)
  })
})

describe('stepOrder', () => {
  it('numbers the steps from top to bottom, branch by branch', () => {
    const edges = [
      { source: 'trigger', target: 'a', branch: 'out' },
      { source: 'trigger', target: 'b', branch: 'out' },
      { source: 'a', target: 'a1', branch: 'out' },
    ]

    expect(stepOrder(edges)).toEqual(['a', 'a1', 'b'])
  })
})
