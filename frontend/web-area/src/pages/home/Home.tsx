import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link as RouterLink } from "react-router";
import AppLayout from "../../components/layout/AppLayout";
import AutomationList from "../../components/automations/AutomationList";
import EmptyAutomations from "../../components/automations/EmptyAutomations";
import FormAlert from "../../components/form/FormAlert";
import Icon from "../../components/ui/Icon";
import { pageTitle, primaryButton } from "../../components/ui/styles";
import { listWorkflows, toAutomation, type Workflow } from "../../api/automations";
import { ideasFor } from "../../data/ideas";
import { useCurrentUser } from "../../hooks/useCurrentUser";

/** Home page: the account's automations (design 3a), or a first-time invitation when there are none (3b). */
function Home() {
  const { t } = useTranslation();
  const user = useCurrentUser();
  // undefined while loading, null when the server can't be reached.
  const [workflows, setWorkflows] = useState<Workflow[] | null | undefined>(undefined);

  useEffect(() => {
    let ignore = false;
    listWorkflows().then((list) => {
      if (!ignore) setWorkflows(list);
    });
    return () => {
      ignore = true;
    };
  }, []);

  const automations = (workflows ?? []).map(toAutomation);
  const isEmpty = workflows !== undefined && workflows !== null && automations.length === 0;

  return (
    <AppLayout user={user} narrow={isEmpty}>
      {isEmpty ? (
        <>
          <div className="flex flex-col gap-1">
            <h1 className={pageTitle}>{t("home.title")}</h1>
            <p className="text-sm text-muted">{t("home.welcome")}</p>
          </div>
          <EmptyAutomations ideas={ideasFor(t)} />
        </>
      ) : (
        <>
          <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-4">
            <h1 className={pageTitle}>{t("home.title")}</h1>
            <RouterLink className={primaryButton} to="/automations/new">
              <Icon small name="plus" />
              {t("home.newAutomation")}
            </RouterLink>
          </div>
          {workflows === null && (
            <FormAlert message={t("home.loadError")} />
          )}
          {automations.length > 0 && (
            <AutomationList
              initial={automations}
              onDeleted={(id) => setWorkflows((list) => list?.filter((w) => String(w.id) !== id))}
            />
          )}
        </>
      )}
    </AppLayout>
  );
}

export default Home;
