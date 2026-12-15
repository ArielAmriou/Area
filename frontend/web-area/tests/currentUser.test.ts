import { describe, expect, it } from 'vitest'
import { initialsOf } from '../src/hooks/useCurrentUser'

describe('initialsOf', () => {
  it('takes the first letter of the first two parts of the email name', () => {
    expect(initialsOf('pierrick.simon@example.com')).toBe('PS')
    expect(initialsOf('ada_lovelace-byron@example.com')).toBe('AL')
  })

  it('gives one letter for a one-part name', () => {
    expect(initialsOf('ada@example.com')).toBe('A')
  })

  it('ignores separators at the start or doubled', () => {
    expect(initialsOf('.ada..lovelace@example.com')).toBe('AL')
  })
})
