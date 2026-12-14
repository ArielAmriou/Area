/** "camille.martin@example.com" → "CM". */
export function initialsOf(email: string): string {
  const parts = email.split("@")[0].split(/[._-]+/).filter(Boolean);
  return parts
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join("");
}
