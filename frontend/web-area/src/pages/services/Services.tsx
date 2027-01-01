import { useEffect, useState } from "react";
import { Button } from "@heroui/react";
import type { TFunction } from "i18next";
import { useTranslation } from "react-i18next";
import FormAlert from "../../components/form/FormAlert";
import AppLayout from "../../components/layout/AppLayout";
import Icon, { type IconName } from "../../components/ui/Icon";
import { Tile } from "../../components/automations/ServiceFlow";
import { iconButton, pageTitle, primaryButton, secondaryButton, surface } from "../../components/ui/styles";
import { listServices, type Service, type ServiceState } from "../../api/services";
import { useCurrentUser } from "../../hooks/useCurrentUser";

const stateStyle: Record<ServiceState, { icon: IconName; color: string }> = {
  connected: { icon: "success", color: "text-success" },
  expired: { icon: "warning", color: "text-warning" },
  disconnected: { icon: "notConnected", color: "text-muted" },
  builtIn: { icon: "success", color: "text-success" },
};

// TODO: start the OAuth flows and the disconnection once the server exposes them
// (until then the server only lists services that need no account).
function ServiceAction({ service }: { service: Service }) {
  const { t } = useTranslation();
  const name = service.name;
  switch (service.state) {
    case "connected":
      return (
        <button
          aria-label={t("services.disconnect", { name })}
          className={`${iconButton} tip-end`}
          data-tip={t("services.disconnect", { name })}
          type="button"
        >
          <Icon name="logout" />
        </button>
      );
    case "expired":
      return (
        <Button aria-label={t("services.reconnectName", { name })} className={primaryButton}>
          {t("services.reconnect")}
        </Button>
      );
    case "disconnected":
      return (
        <Button aria-label={t("services.connectName", { name })} className={`${secondaryButton} px-6`} variant="outline">
          {t("services.connect")}
        </Button>
      );
    case "builtIn":
      return (
        <span
          aria-label={t("services.nothingToConnect")}
          className="tip-end inline-grid size-12 shrink-0 cursor-help place-items-center rounded-[10px] text-muted"
          data-tip={t("services.nothingToConnect")}
          role="img"
          tabIndex={0}
        >
          <Icon name="info" />
        </span>
      );
  }
}

/** "2 triggers", "1 reaction", "2 triggers, 1 reaction". */
function capabilities({ actionCount, reactionCount }: Service, t: TFunction): string {
  const parts = [];
  if (actionCount > 0) parts.push(t("services.trigger", { count: actionCount }));
  if (reactionCount > 0) parts.push(t("services.reaction", { count: reactionCount }));
  return parts.join(", ");
}

function ServiceCard({ service }: { service: Service }) {
  const { t } = useTranslation();
  const { icon, color } = stateStyle[service.state];
  const label = t(`services.${service.state}`);
  // Service names are proper names, except this one.
  const name = service.id === "ai" ? t("ai.serviceName") : service.name;
  return (
    <li
      className={`${surface} flex flex-wrap items-center gap-4 p-6 max-sm:p-4 ${
        service.state === "expired" ? "border-warning" : ""
      }`}
    >
      <Tile large step={service.tile} />
      <div className="flex grow basis-0 flex-col gap-1">
        <h2 className="text-[17px] leading-6 font-semibold tracking-tight">{name}</h2>
        <p className="flex flex-wrap items-center gap-2 text-sm">
          <span className={`inline-flex items-center gap-1.25 font-semibold ${color}`}>
            <Icon small name={icon} />
            {label}
          </span>
          <span className="text-muted">· {capabilities(service, t)}</span>
        </p>
      </div>
      <ServiceAction service={{ ...service, name }} />
    </li>
  );
}

/** The services of the server, with their connection state (design 4). */
function Services() {
  const { t } = useTranslation();
  const user = useCurrentUser();
  // undefined while loading, null when the server can't be reached.
  const [services, setServices] = useState<Service[] | null | undefined>(undefined);

  useEffect(() => {
    let ignore = false;
    listServices().then((list) => {
      if (!ignore) setServices(list);
    });
    return () => {
      ignore = true;
    };
  }, []);

  const list = services ?? [];
  const toLink = list.filter((s) => s.state !== "builtIn");
  const linked = toLink.filter((s) => s.state === "connected" || s.state === "expired").length;
  const expired = list.filter((s) => s.state === "expired").map((s) => s.name);
  const warning =
    expired.length > 0 ? t("services.reconnectWarning", { names: expired.join(", ") }) : null;

  return (
    <AppLayout user={user}>
      <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-4">
        <h1 className={pageTitle}>{t("services.title")}</h1>
        {toLink.length > 0 && (
          <p className="text-sm text-muted">
            {t("services.linked", { linked, total: toLink.length })}
          </p>
        )}
      </div>

      {warning && (
        <div className="flex items-center gap-3 rounded-[10px] border border-warning bg-warning-soft py-2 pr-2 pl-4 text-sm">
          <span className="text-warning">
            <Icon name="warning" />
          </span>
          <p className="grow py-3">{warning}</p>
        </div>
      )}

      {services === null && <FormAlert message={t("services.loadError")} />}

      <ul aria-label={t("services.listLabel")} className="grid grid-cols-[repeat(auto-fill,minmax(min(360px,100%),1fr))] gap-4">
        {list.map((service) => (
          <ServiceCard key={service.id} service={service} />
        ))}
      </ul>
    </AppLayout>
  );
}

export default Services;
