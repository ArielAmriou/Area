import { Dropdown, Label } from "@heroui/react";
import { useTranslation } from "react-i18next";
import { languageNames, languages } from "../../i18n";
import { useLanguage } from "../../i18n/useLanguage";
import Icon from "../ui/Icon";

/**
 * A menu to choose the language of the texts. Each language is written in that language, so
 * someone who can't read the current one still finds theirs. The choice is kept for the next visits.
 */
function LanguageSwitch({ className = "" }: { className?: string }) {
  const { t, i18n } = useTranslation();
  const current = useLanguage();

  return (
    <Dropdown>
      <Dropdown.Trigger
        aria-label={t("language.choose")}
        className={`tip-end inline-grid h-12 min-w-12 shrink-0 cursor-pointer place-items-center rounded-[10px] px-3 text-sm font-semibold ${className}`}
        data-tip={t("language.choose")}
      >
        {current.toUpperCase()}
      </Dropdown.Trigger>
      <Dropdown.Popover className="min-w-44" placement="bottom end">
        <Dropdown.Menu
          aria-label={t("language.choose")}
          onAction={(key) => void i18n.changeLanguage(String(key))}
        >
          {languages.map((language) => (
            <Dropdown.Item key={language} id={language} lang={language} textValue={languageNames[language]}>
              <div className="flex w-full items-center justify-between gap-2">
                <Label>{languageNames[language]}</Label>
                {language === current && <Icon small name="check" />}
              </div>
            </Dropdown.Item>
          ))}
        </Dropdown.Menu>
      </Dropdown.Popover>
    </Dropdown>
  );
}

export default LanguageSwitch;
