// Dates and durations in the language of the texts. Pass the language of `useLanguage()`, or the
// t() of `useTranslation()`, so the text changes with it.
import type { TFunction } from "i18next";
import type { Language } from ".";

const units: [Intl.RelativeTimeFormatUnit, number][] = [
  ["year", 365 * 24 * 3600],
  ["month", 30 * 24 * 3600],
  ["week", 7 * 24 * 3600],
  ["day", 24 * 3600],
  ["hour", 3600],
  ["minute", 60],
];

/** "3 days ago", "yesterday", "now" (or "il y a 3 jours", "hier", "maintenant"). */
export function timeAgo(isoDate: string, language: Language, now: number = Date.now()): string {
  const relativeTime = new Intl.RelativeTimeFormat(language, { numeric: "auto" });
  const seconds = (new Date(isoDate).getTime() - now) / 1000;
  for (const [unit, size] of units) {
    if (Math.abs(seconds) >= size) return relativeTime.format(Math.round(seconds / size), unit);
  }
  return relativeTime.format(0, "second");
}

const months = [
  "date.month0",
  "date.month1",
  "date.month2",
  "date.month3",
  "date.month4",
  "date.month5",
  "date.month6",
  "date.month7",
  "date.month8",
  "date.month9",
  "date.month10",
  "date.month11",
] as const;

/**
 * "December 14, 2026" (or "14 décembre 2026"), in the phone's time zone. Written with the texts:
 * Hermes only partly supports Intl.DateTimeFormat, and no polyfill is loaded for it.
 */
export function formatDate(isoDate: string, t: TFunction): string {
  const date = new Date(isoDate);
  return t("date.long", { month: t(months[date.getMonth()]), day: date.getDate(), year: date.getFullYear() });
}
