import { useLocales } from "expo-localization";
import { useEffect } from "react";
import { useTranslation } from "react-i18next";
import i18n, { isLanguage, languageOf, type Language } from ".";

/**
 * The language the texts are shown in. It is read with t(), which changes with the language, so
 * the component shows its dates again when the language changes.
 */
export function useLanguage(): Language {
  const { t } = useTranslation();
  const language = t("language.code");
  return isLanguage(language) ? language : "en";
}

/**
 * Follows the language of the phone while the app runs. Android keeps the app open when the
 * person changes it; iOS restarts the app, so the language read at startup is already right.
 */
export function useDeviceLanguage() {
  const language = languageOf(useLocales());
  useEffect(() => {
    if (i18n.language !== language) void i18n.changeLanguage(language);
  }, [language]);
}
