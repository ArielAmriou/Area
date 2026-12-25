import { useTranslation } from "react-i18next";

/**
 * Switches the texts to the other language. The button is written in that language, so someone
 * who can't read the current one still finds it. The choice is kept for the next visits.
 */
function LanguageSwitch({ className = "" }: { className?: string }) {
  const { t, i18n } = useTranslation();
  const other = t("language.otherCode");

  return (
    <button
      aria-label={t("language.switchTo")}
      className={`tip-end inline-grid h-12 min-w-12 shrink-0 cursor-pointer place-items-center rounded-[10px] px-3 text-sm font-semibold ${className}`}
      data-tip={t("language.otherName")}
      lang={other}
      type="button"
      onClick={() => void i18n.changeLanguage(other)}
    >
      {other.toUpperCase()}
    </button>
  );
}

export default LanguageSwitch;
