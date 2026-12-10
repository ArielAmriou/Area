import { useState } from "react";
import { Link as RouterLink } from "react-router";
import AppLayout from "../../Components/layout/AppLayout";
import AutomationList from "../../Components/automations/AutomationList";
import DebugToggle from "../../Components/layout/DebugToggle";
import EmptyAutomations from "../../Components/automations/EmptyAutomations";
import Icon from "../../Components/ui/Icon";
import { pageTitle, primaryButton } from "../../Components/ui/styles";
import { exampleAutomations, ideas } from "../../exampleAutomations";
import { initialsOf, useCurrentUser } from "../../useCurrentUser";

/** Home page: the account's automations (design 3a), or a first-time invitation when there are none (3b). */
function Home() {
  const user = useCurrentUser();
  // TODO: load the automations from the server; until then the debug button picks the view.
  const [showEmpty, setShowEmpty] = useState(false);
  const automations = showEmpty ? [] : exampleAutomations;

  return (
    <AppLayout initials={user ? initialsOf(user.email) : "…"} narrow={automations.length === 0}>
      {automations.length > 0 ? (
        <>
          <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-4">
            <h1 className={pageTitle}>My automations</h1>
            <RouterLink className={primaryButton} to="/automations/new">
              <Icon small name="plus" />
              New automation
            </RouterLink>
          </div>
          <AutomationList initial={automations} />
        </>
      ) : (
        <>
          <div className="flex flex-col gap-1">
            <h1 className={pageTitle}>My automations</h1>
            <p className="text-sm text-muted">Welcome.</p>
          </div>
          <EmptyAutomations ideas={ideas} />
        </>
      )}

      <DebugToggle
        label={showEmpty ? "show automations" : "show empty account"}
        onPress={() => setShowEmpty(!showEmpty)}
      />
    </AppLayout>
  );
}

export default Home;
