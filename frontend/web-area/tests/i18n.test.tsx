import { afterEach, describe, expect, it, vi } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { Trans } from 'react-i18next'
import i18n, { currentLanguage, languageNames, languages } from '../src/i18n'
import { formatTime, timeAgo } from '../src/i18n/format'
import en from '../src/i18n/locales/en'
import de from '../src/i18n/locales/de'
import es from '../src/i18n/locales/es'
import fr from '../src/i18n/locales/fr'
import italian from '../src/i18n/locales/it'

/** Every key of a nested texts object, as "a.b.c". */
function keysOf(texts: object, prefix = ''): string[] {
  return Object.entries(texts).flatMap(([key, value]) =>
    typeof value === 'string' ? [prefix + key] : keysOf(value, `${prefix}${key}.`),
  )
}

afterEach(async () => {
  vi.useRealTimers()
  await i18n.changeLanguage('en')
})

describe('translations', () => {
  it.each([
    ['French', fr],
    ['Spanish', es],
    ['German', de],
    ['Italian', italian],
  ])('has the same keys in %s as in English', (_, texts) => {
    expect(keysOf(texts).sort()).toEqual(keysOf(en).sort())
  })

  it('names every language and gives its own code', async () => {
    for (const language of languages) {
      await i18n.changeLanguage(language)

      expect(languageNames[language]).toBeTruthy()
      expect(currentLanguage()).toBe(language)
      expect(i18n.t('language.code')).toBe(language)
    }
  })

  it('switches the texts and the language code', async () => {
    await i18n.changeLanguage('fr')

    expect(i18n.t('home.title')).toBe('Mes automatisations')
    expect(currentLanguage()).toBe('fr')
  })

  it('reads a regional browser language as its language', async () => {
    await i18n.changeLanguage('fr-CA')

    expect(currentLanguage()).toBe('fr')
  })

  it('falls back to English for a language it does not have', async () => {
    await i18n.changeLanguage('ja')

    expect(currentLanguage()).toBe('en')
    expect(i18n.t('home.title')).toBe('My automations')
  })

  it('uses the plural of each language', async () => {
    expect(i18n.t('services.trigger', { count: 1 })).toBe('1 trigger')
    expect(i18n.t('services.trigger', { count: 2 })).toBe('2 triggers')

    await i18n.changeLanguage('fr')
    expect(i18n.t('services.reaction', { count: 0 })).toBe('0 réaction')
    expect(i18n.t('services.reaction', { count: 3 })).toBe('3 réactions')
  })

  it('keeps the braces of the placeholders in the hint of a step', () => {
    const html = renderToStaticMarkup(
      <Trans
        components={{
          previous: <code>{'{{previous.name}}'}</code>,
          previousNode: <code>{'{{previous_node}}'}</code>,
          date: <code>{'{{previous.date}}'}</code>,
          trigger: <code>{'{{trigger.name}}'}</code>,
          nodes: <code>{'{{nodes.n1.name}}'}</code>,
        }}
        i18nKey="step.hint"
      />,
    )

    expect(html).toContain('write <code>{{previous.name}}</code> in a field')
    expect(html).toContain('with <code>{{nodes.n1.name}}</code>.')
  })
})

describe('format', () => {
  it('says how long ago in the language given', () => {
    vi.useFakeTimers({ now: new Date('2026-12-14T08:00:00Z') })

    expect(timeAgo('2026-12-11T08:00:00Z', 'en')).toBe('3 days ago')
    expect(timeAgo('2026-12-11T08:00:00Z', 'fr')).toBe('il y a 3 jours')
  })

  it('says "now" for less than a minute', () => {
    vi.useFakeTimers({ now: new Date('2026-12-11T08:00:30Z') })

    expect(timeAgo('2026-12-11T08:00:00Z', 'en')).toBe('now')
  })

  it('writes the time as each language does', () => {
    const date = new Date(2026, 11, 11, 15, 5)

    expect(formatTime(date, 'en')).toBe('3:05 PM')
    expect(formatTime(date, 'fr')).toBe('15:05')
  })
})
