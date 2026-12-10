import { Button } from "@heroui/react";
import AppLayout from "../../Components/layout/AppLayout";
import Icon, { type IconName } from "../../Components/ui/Icon";
import { Tile } from "../../Components/automations/ServiceFlow";
import { iconButton, pageTitle, primaryButton, secondaryButton, surface } from "../../Components/ui/styles";
import { exampleServices, exampleServicesWarning, type Service, type ServiceState } from "../../exampleServices";
import { initialsOf, useCurrentUser } from "../../useCurrentUser";

const stateStyle: Record<ServiceState, { icon: IconName; color: string; label: string }> = {
  connected: { icon: "success", color: "text-success", label: "Connected" },
  expired: { icon: "warning", color: "text-warning", label: "Needs attention" },
  disconnected: { icon: "notConnected", color: "text-muted", label: "Not connected" },
  builtIn: { icon: "success", color: "text-success", label: "Ready to use" },
};

// TODO: start the OAuth flows and the disconnection once the server exposes them.
function ServiceAction({ service }: { service: Service }) {
  switch (service.state) {
    case "connected":
      return (
        <button
          aria-label={`Disconnect ${service.name}`}
          className={`${iconButton} tip-end`}
          data-tip={`Disconnect ${service.name}`}
          type="button"
        >
          <Icon name="logout" />
        </button>
      );
    case "expired":
      return (
        <Button aria-label={`Reconnect ${service.name}`} className={primaryButton}>
          Reconnect
        </Button>
      );
    case "disconnected":
      return (
        <Button aria-label={`Connect ${service.name}`} className={`${secondaryButton} px-6`} variant="outline">
          Connect
        </Button>
      );
    case "builtIn":
      return (
        <span
          aria-label="Nothing to connect"
          className="tip-end inline-grid size-12 shrink-0 cursor-help place-items-center rounded-[10px] text-muted"
          data-tip="Nothing to connect"
          role="img"
          tabIndex={0}
        >
          <Icon name="info" />
        </span>
      );
  }
}

function ServiceCard({ service }: { service: Service }) {
  const { icon, color, label } = stateStyle[service.state];
  return (
    <li
      className={`${surface} flex flex-wrap items-center gap-4 p-6 max-sm:p-4 ${
        service.state === "expired" ? "border-warning" : ""
      }`}
    >
      <Tile large step={service.tile} />
      <div className="flex grow basis-0 flex-col gap-1">
        <h2 className="text-[17px] leading-6 font-semibold tracking-tight">{service.name}</h2>
        <span className={`inline-flex items-center gap-1.25 text-sm font-semibold ${color}`}>
          <Icon small name={icon} />
          {label}
        </span>
      </div>
      <ServiceAction service={service} />
    </li>
  );
}

/** The services the account can link, with their connection state (design 4). */
function Services() {
  const user = useCurrentUser();
  const services = exampleServices;
  const linked = services.filter((s) => s.state === "connected" || s.state === "expired").length;
  const warning = services.some((s) => s.state === "expired") ? exampleServicesWarning : null;

  return (
    <AppLayout initials={user ? initialsOf(user.email) : "…"}>
      <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-4">
        <h1 className={pageTitle}>Services</h1>
        <p className="text-sm text-muted">
          {linked} of {services.length} connected
        </p>
      </div>

      {warning && (
        <div className="flex items-center gap-3 rounded-[10px] border border-warning bg-warning-soft py-2 pr-2 pl-4 text-sm">
          <span className="text-warning">
            <Icon name="warning" />
          </span>
          <p className="grow py-3">{warning}</p>
        </div>
      )}

      <ul aria-label="Available services" className="grid grid-cols-[repeat(auto-fill,minmax(min(360px,100%),1fr))] gap-4">
        {services.map((service) => (
          <ServiceCard key={service.id} service={service} />
        ))}
      </ul>
    </AppLayout>
  );
}

export default Services;
