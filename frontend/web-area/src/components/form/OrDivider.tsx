import { useTranslation } from "react-i18next";

function OrDivider() {
  const { t } = useTranslation();
  return (
    <div aria-hidden="true" className="flex items-center gap-3">
      <span className="h-px flex-1 bg-separator" />
      <span className="text-sm text-muted">{t("auth.or")}</span>
      <span className="h-px flex-1 bg-separator" />
    </div>
  );
}

export default OrDivider;
