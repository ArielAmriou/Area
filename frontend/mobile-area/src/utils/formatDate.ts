const months = [
  "January",
  "February",
  "March",
  "April",
  "May",
  "June",
  "July",
  "August",
  "September",
  "October",
  "November",
  "December",
];

/**
 * "December 14, 2026", in the phone's time zone. Written by hand: Hermes only partly supports
 * Intl.DateTimeFormat, and no polyfill is loaded for it.
 */
export function formatDate(isoDate: string): string {
  const date = new Date(isoDate);
  return `${months[date.getMonth()]} ${date.getDate()}, ${date.getFullYear()}`;
}
