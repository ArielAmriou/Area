// i18next setup, imported once by the app entry (index.ts) and by the Jest setup, before any screen.
// The texts follow the language of the phone: https://docs.expo.dev/guides/localization/
// https://www.i18next.com/overview/configuration-options
import { getLocales, type Locale } from "expo-localization";
import { createInstance } from "i18next";
import { initReactI18next } from "react-i18next";
import de from "./locales/de";
import en from "./locales/en";
import es from "./locales/es";
import fr from "./locales/fr";
import it from "./locales/it";

export const languages = ["en", "fr", "es", "de", "it"] as const;
export type Language = (typeof languages)[number];

export function isLanguage(code: string | null | undefined): code is Language {
  return languages.some((language) => language === code);
}

/** The first language of the phone the app has, in the person's order of preference, else English. */
export function languageOf(locales: readonly Locale[]): Language {
  return locales.map((locale) => locale.languageCode).find(isLanguage) ?? "en";
}

// The instance of the app, given to react-i18next for useTranslation().
const i18n = createInstance();

void i18n.use(initReactI18next).init({
  resources: {
    en: { translation: en },
    fr: { translation: fr },
    es: { translation: es },
    de: { translation: de },
    it: { translation: it },
  },
  lng: languageOf(getLocales()),
  supportedLngs: languages,
  fallbackLng: "en",
  // React escapes what it renders.
  interpolation: { escapeValue: false },
});

export default i18n;
