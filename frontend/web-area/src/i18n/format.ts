// Dates and durations in the language of the texts. Pass the language of `useLanguage()`, so the
// text changes with it.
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
export function timeAgo(isoDate: string, language: Language): string {
  const relativeTime = new Intl.RelativeTimeFormat(language, { numeric: "auto" });
  const seconds = (new Date(isoDate).getTime() - Date.now()) / 1000;
  for (const [unit, size] of units) {
    if (Math.abs(seconds) >= size) return relativeTime.format(Math.round(seconds / size), unit);
  }
  return relativeTime.format(0, "second");
}

/** "3:05 PM" (or "15:05"). */
export function formatTime(date: Date, language: Language): string {
  return new Intl.DateTimeFormat(language, { hour: "numeric", minute: "2-digit" }).format(date);
}

/** "December 11, 2026" (or "11 décembre 2026"). */
export function formatLongDate(date: Date, language: Language): string {
  return new Intl.DateTimeFormat(language, { dateStyle: "long" }).format(date);
}
