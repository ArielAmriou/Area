// i18next setup, imported once by main.tsx before the first render.
// https://www.i18next.com/overview/configuration-options
// https://github.com/i18next/i18next-browser-languageDetector#detector-options
import i18n from "i18next";
import LanguageDetector from "i18next-browser-languagedetector";
import { initReactI18next } from "react-i18next";
import en from "./locales/en";
import de from "./locales/de";
import es from "./locales/es";
import fr from "./locales/fr";
import it from "./locales/it";

export const languages = ["en", "fr", "es", "de", "it"] as const;
export type Language = (typeof languages)[number];

/** The name of each language, written in that language, so anyone finds theirs in the menu. */
export const languageNames: Record<Language, string> = {
  en: "English",
  fr: "Français",
  es: "Español",
  de: "Deutsch",
  it: "Italiano",
};

export function isLanguage(code: string | undefined): code is Language {
  return languages.some((language) => language === code);
}

void i18n
  .use(LanguageDetector)
  .use(initReactI18next)
  .init({
    resources: {
      en: { translation: en },
      fr: { translation: fr },
      es: { translation: es },
      de: { translation: de },
      it: { translation: it },
    },
    supportedLngs: languages,
    // "fr-FR" from the browser reads as "fr".
    load: "languageOnly",
    fallbackLng: "en",
    // The language chosen with the switch, else the browser's. The choice is kept in localStorage.
    detection: { order: ["localStorage", "navigator"], caches: ["localStorage"] },
    // React escapes what it renders.
    interpolation: { escapeValue: false },
  });

/** The language the texts are shown in, for `Intl` formats and the `lang` of the page. */
export function currentLanguage(): Language {
  const language = i18n.resolvedLanguage;
  return isLanguage(language) ? language : "en";
}

// Screen readers and the browser read the page in the right language.
const setPageLanguage = () => {
  if (typeof document !== "undefined") document.documentElement.lang = currentLanguage();
};
setPageLanguage();
i18n.on("languageChanged", setPageLanguage);

export default i18n;
