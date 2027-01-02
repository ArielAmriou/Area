import { useState, type ReactNode } from "react";
import { Button } from "@heroui/react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router";
import { deleteAccount } from "../../api/auth";
import FormAlert from "../../components/form/FormAlert";
import AppLayout from "../../components/layout/AppLayout";
import ConfirmDialog from "../../components/ui/ConfirmDialog";
import Icon from "../../components/ui/Icon";
import { pageTitle, secondaryButton, surface } from "../../components/ui/styles";
import { initialsOf, useCurrentUser } from "../../hooks/useCurrentUser";
import { formatLongDate } from "../../i18n/format";
import { useLanguage } from "../../i18n/useLanguage";

const sectionTitle = "text-[17px] leading-6 font-semibold tracking-tight";

/** One line of the account details: a label, then its value. */
function Detail({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1 border-t border-separator py-3 first:border-t-0">
      <dt className="text-sm text-muted">{label}</dt>
      <dd className="text-sm font-semibold break-all">{children}</dd>
    </div>
  );
}

/** Profile page: the details of the signed-in account, and a way to delete it. */
function Profile() {
  const { t } = useTranslation();
  const language = useLanguage();
  const user = useCurrentUser();
  const navigate = useNavigate();
  const [isConfirming, setConfirming] = useState(false);
  const [isPending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const onDelete = async () => {
    setError(null);
    setPending(true);
    try {
      const status = await deleteAccount();
      if (status === 204) {
        navigate("/register", { replace: true });
        return;
      }
      setError(t("profile.cantDelete"));
    } catch {
      setError(t("common.cantReach"));
    } finally {
      setPending(false);
      setConfirming(false);
    }
  };

  return (
    <AppLayout narrow user={user}>
      <h1 className={pageTitle}>{t("profile.title")}</h1>

      <section aria-labelledby="details-title" className={`${surface} flex flex-col gap-4 p-6 max-sm:p-4`}>
        <div className="flex items-center gap-4">
          <span className="grid size-16 shrink-0 place-items-center rounded-full border-2 border-edge bg-brand text-xl font-bold text-brand-foreground">
            {user ? initialsOf(user.email) : "…"}
          </span>
          <div className="flex min-w-0 flex-col">
            <h2 className={sectionTitle} id="details-title">
              {t("profile.yourAccount")}
            </h2>
            <span className="truncate text-sm text-muted">{user?.email ?? t("common.loading")}</span>
          </div>
        </div>
        {user && (
          <dl className="flex flex-col">
            <Detail label={t("profile.email")}>{user.email}</Detail>
            <Detail label={t("profile.memberSince")}>{formatLongDate(new Date(user.created_at), language)}</Detail>
            <Detail label={t("profile.role")}>{user.is_superuser ? t("profile.admin") : t("profile.member")}</Detail>
          </dl>
        )}
        <p className="flex items-start gap-2 rounded-[10px] bg-sunken p-3 text-sm text-muted">
          <Icon small name="info" />
          {t("profile.cantChange")}
        </p>
      </section>

      <section aria-labelledby="delete-title" className={`${surface} flex flex-col gap-4 p-6 max-sm:p-4`}>
        <div className="flex flex-col gap-1">
          <h2 className={sectionTitle} id="delete-title">
            {t("profile.deleteTitle")}
          </h2>
          <p className="text-sm text-muted">{t("profile.deleteText")}</p>
        </div>
        {error && <FormAlert message={error} />}
        <Button
          className={`${secondaryButton} w-fit border-danger bg-surface px-6 text-danger`}
          isDisabled={!user}
          variant="outline"
          onPress={() => setConfirming(true)}
        >
          <Icon small name="trash" />
          {t("profile.deleteButton")}
        </Button>
      </section>

      <ConfirmDialog
        confirmLabel={t("profile.deleteButton")}
        isOpen={isConfirming}
        isPending={isPending}
        title={t("profile.confirmTitle")}
        onConfirm={() => void onDelete()}
        onOpenChange={setConfirming}
      >
        <p>
          <strong>{user?.email}</strong> {t("profile.confirmText")}
        </p>
      </ConfirmDialog>
    </AppLayout>
  );
}

export default Profile;
