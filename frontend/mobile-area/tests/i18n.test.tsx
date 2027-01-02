import { afterEach, describe, expect, it } from "@jest/globals";
import type { Locale } from "expo-localization";

import i18n, { languageOf, languages } from "@/i18n";
import { formatDate, timeAgo } from "@/i18n/format";
import de from "@/i18n/locales/de";
import en from "@/i18n/locales/en";
import es from "@/i18n/locales/es";
import fr from "@/i18n/locales/fr";
import italian from "@/i18n/locales/it";

/** Every key of a nested texts object, as "a.b.c". */
function keysOf(texts: object, prefix = ""): string[] {
  return Object.entries(texts).flatMap(([key, value]) =>
    typeof value === "string" ? [prefix + key] : keysOf(value, `${prefix}${key}.`),
  );
}

/** The locales of a phone, in its order of preference: only the language code matters here. */
function phone(...codes: (string | null)[]): Locale[] {
  return codes.map((languageCode) => ({ languageCode }) as Locale);
}

afterEach(async () => {
  await i18n.changeLanguage("en");
});

describe("translations", () => {
  it.each([
    ["French", fr],
    ["Spanish", es],
    ["German", de],
    ["Italian", italian],
  ])("has the same keys in %s as in English", (_, texts) => {
    expect(keysOf(texts).sort()).toEqual(keysOf(en).sort());
  });

  it("gives each language its own code", async () => {
    for (const language of languages) {
      await i18n.changeLanguage(language);

      expect(i18n.t("language.code")).toBe(language);
    }
  });
});

describe("language of the phone", () => {
  it("takes the first language of the phone", () => {
    expect(languageOf(phone("fr", "en"))).toBe("fr");
  });

  it("skips the languages the app doesn't have", () => {
    expect(languageOf(phone("ja", "de", "en"))).toBe("de");
  });

  it("falls back to English", () => {
    expect(languageOf(phone("ja", null))).toBe("en");
  });
});

describe("format", () => {
  const now = new Date("2026-12-14T08:00:00Z").getTime();

  it("says how long ago in the language given", () => {
    expect(timeAgo("2026-12-11T08:00:00Z", "en", now)).toBe("3 days ago");
    expect(timeAgo("2026-12-11T08:00:00Z", "fr", now)).toBe("il y a 3 jours");
    expect(timeAgo("2026-12-11T08:00:00Z", "de", now)).toBe("vor 3 Tagen");
  });

  it("writes a date as each language does", async () => {
    await i18n.changeLanguage("fr");
    expect(formatDate("2026-03-05T12:00:00", i18n.t)).toBe("5 mars 2026");

    await i18n.changeLanguage("de");
    expect(formatDate("2026-03-05T12:00:00", i18n.t)).toBe("5. März 2026");
  });

  it("translates a notice of the automations list", async () => {
    await i18n.changeLanguage("fr");

    expect(i18n.t("workflows.turnedOn", { name: "Mail alert" })).toBe("« Mail alert » est activée.");
  });
});
