import { useState } from "react";
import { Link as RouterLink } from "react-router";
import type { Automation, AutomationStatus } from "../../exampleAutomations";
import Icon, { type IconName } from "../ui/Icon";
import OnOffSwitch from "../ui/OnOffSwitch";
import ServiceFlow from "./ServiceFlow";
import { iconButton, surface } from "../ui/styles";

const statusStyle: Record<AutomationStatus | "off", { icon: IconName; color: string }> = {
  failed: { icon: "failed", color: "text-danger" },
  retrying: { icon: "retry", color: "text-warning" },
  succeeded: { icon: "success", color: "text-success" },
  scheduled: { icon: "scheduled", color: "text-accent" },
  off: { icon: "paused", color: "text-muted" },
};

function AutomationRow({ automation, onToggle }: { automation: Automation; onToggle: (isOn: boolean) => void }) {
  const { name, steps, isOn, status, statusLabel, detail, offDetail } = automation;
  const shown = isOn ? status : "off";
  const { icon, color } = statusStyle[shown];

  return (
    <li
      className={`flex flex-wrap items-center gap-x-4 gap-y-2 border-t border-separator px-6 py-4 first:rounded-t-[14px] first:border-t-0 last:rounded-b-[14px] max-sm:px-4 ${
        shown === "failed" ? "bg-danger-soft" : ""
      }`}
    >
      <ServiceFlow stacked steps={steps} />
      <div className="flex min-w-50 grow basis-0 flex-col gap-1">
        <h2 className="text-[17px] leading-6 font-semibold tracking-tight">{name}</h2>
        <p className="flex flex-wrap items-center gap-2 text-sm">
          <span className={`inline-flex items-center gap-1.25 font-semibold whitespace-nowrap ${color}`}>
            <Icon small name={icon} />
            {isOn ? statusLabel : "Off"}
          </span>
          <span className="text-muted">· {isOn ? detail : (offDetail ?? detail)}</span>
          {shown === "failed" && (
            <>
              <span className="text-muted">·</span>
              <RouterLink className="font-semibold text-link underline underline-offset-4" to="/activity">
                See what happened
              </RouterLink>
            </>
          )}
        </p>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <OnOffSwitch isOn={isOn} label={name} onChange={onToggle} />
        <RouterLink
          aria-label={`See the activity of ${name}`}
          className={iconButton}
          data-tip="See the activity"
          to="/activity"
        >
          <Icon name="activity" />
        </RouterLink>
        <RouterLink aria-label={`Edit ${name}`} className={iconButton} data-tip="Edit" to="/automations/edit">
          <Icon name="pencil" />
        </RouterLink>
      </div>
    </li>
  );
}

/** The automations of the account, each with its last status, an on/off switch and its links. */
function AutomationList({ initial }: { initial: Automation[] }) {
  const [automations, setAutomations] = useState(initial);
  const [undo, setUndo] = useState<{ previous: Automation[]; message: string } | null>(null);

  const toggle = (id: string, isOn: boolean) => {
    const target = automations.find((a) => a.id === id);
    if (!target) return;
    // TODO: send the change to the server once it has an automations API.
    setUndo({ previous: automations, message: `${target.name} is ${isOn ? "on" : "off"}.` });
    setAutomations(automations.map((a) => (a.id === id ? { ...a, isOn } : a)));
  };

  return (
    <>
      <div aria-live="polite">
        {undo && (
          <div className="flex items-center gap-3 rounded-[10px] border border-accent bg-accent-soft py-2 pr-2 pl-4 text-sm">
            <span className="text-accent">
              <Icon name="info" />
            </span>
            <p className="grow">{undo.message}</p>
            <button
              className="h-12 rounded-[10px] px-6 font-semibold hover:bg-sunken"
              type="button"
              onClick={() => {
                setAutomations(undo.previous);
                setUndo(null);
              }}
            >
              Undo
            </button>
          </div>
        )}
      </div>

      <ul aria-label="Automations" className={surface}>
        {automations.map((automation) => (
          <AutomationRow
            key={automation.id}
            automation={automation}
            onToggle={(isOn) => toggle(automation.id, isOn)}
          />
        ))}
      </ul>
    </>
  );
}

export default AutomationList;
