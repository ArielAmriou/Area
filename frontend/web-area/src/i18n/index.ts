// i18next setup, imported once by main.tsx before the first render.
// https://www.i18next.com/overview/configuration-options
// https://github.com/i18next/i18next-browser-languageDetector#detector-options
import i18n from "i18next";
import LanguageDetector from "i18next-browser-languagedetector";
import { initReactI18next } from "react-i18next";
import en from "./locales/en";
import fr from "./locales/fr";

export const languages = ["en", "fr"] as const;
export type Language = (typeof languages)[number];

void i18n
  .use(LanguageDetector)
  .use(initReactI18next)
  .init({
    resources: { en: { translation: en }, fr: { translation: fr } },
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
  return i18n.resolvedLanguage === "fr" ? "fr" : "en";
}

// Screen readers and the browser read the page in the right language.
const setPageLanguage = () => {
  if (typeof document !== "undefined") document.documentElement.lang = currentLanguage();
};
setPageLanguage();
i18n.on("languageChanged", setPageLanguage);

export default i18n;
