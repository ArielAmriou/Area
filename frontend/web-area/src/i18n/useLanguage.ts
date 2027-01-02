import { useTranslation } from "react-i18next";
import { isLanguage, type Language } from ".";

/**
 * The language the texts are shown in. It is read with t(), which changes with the language, so
 * the component shows its dates again when the person switches.
 */
export function useLanguage(): Language {
  const { t } = useTranslation();
  const language = t("language.code");
  return isLanguage(language) ? language : "en";
}
