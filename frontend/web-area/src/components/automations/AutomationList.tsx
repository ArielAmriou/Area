import { useState } from "react";
import { Link as RouterLink } from "react-router";
import { deleteWorkflow, setWorkflowOn, type Automation, type AutomationStatus } from "../../api/automations";
import ConfirmDialog from "../ui/ConfirmDialog";
import Icon, { type IconName } from "../ui/Icon";
import OnOffSwitch from "../ui/OnOffSwitch";
import ServiceFlow from "./ServiceFlow";
import { iconButton, surface } from "../ui/styles";

const statusStyle: Record<AutomationStatus | "on" | "off", { icon: IconName; color: string }> = {
  failed: { icon: "failed", color: "text-danger" },
  retrying: { icon: "retry", color: "text-warning" },
  succeeded: { icon: "success", color: "text-success" },
  scheduled: { icon: "scheduled", color: "text-accent" },
  on: { icon: "success", color: "text-success" },
  off: { icon: "paused", color: "text-muted" },
};

type AutomationRowProps = {
  automation: Automation;
  /** Absent when the switch can't be used yet. */
  onToggle?: (isOn: boolean) => void;
  onDelete: () => void;
};

function AutomationRow({ automation, onToggle, onDelete }: AutomationRowProps) {
  const { name, steps, isOn, status, statusLabel, detail, offDetail } = automation;
  const shown = isOn ? (status ?? "on") : "off";
  const { icon, color } = statusStyle[shown];

  return (
    <li
      className={`flex flex-wrap items-center gap-x-4 gap-y-2 border-t border-separator px-6 py-4 first:rounded-t-[14px] first:border-t-0 last:rounded-b-[14px] max-sm:px-4 ${
        shown === "failed" ? "bg-danger-soft" : ""
      }`}
    >
      {steps.length > 0 && <ServiceFlow stacked steps={steps} />}
      <div className="flex min-w-50 grow basis-0 flex-col gap-1">
        <h2 className="text-[17px] leading-6 font-semibold tracking-tight">{name}</h2>
        <p className="flex flex-wrap items-center gap-2 text-sm">
          <span className={`inline-flex items-center gap-1.25 font-semibold whitespace-nowrap ${color}`}>
            <Icon small name={icon} />
            {isOn ? (statusLabel ?? "On") : "Off"}
          </span>
          <span className="text-muted">· {isOn ? detail : (offDetail ?? detail)}</span>
        </p>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <OnOffSwitch isOn={isOn} label={name} onChange={onToggle} />
        <RouterLink aria-label={`Edit ${name}`} className={iconButton} data-tip="Edit" to={`/automations/${automation.id}/edit`}>
          <Icon name="pencil" />
        </RouterLink>
        <button
          aria-label={`Delete ${name}`}
          className={`${iconButton} tip-end`}
          data-tip="Delete"
          type="button"
          onClick={onDelete}
        >
          <Icon name="trash" />
        </button>
      </div>
    </li>
  );
}

type AutomationListProps = {
  initial: Automation[];
  /** Called once an automation is deleted on the server. */
  onDeleted?: (id: string) => void;
};

/**
 * A message under the title: after a change (with a way to undo a switch), or when it failed.
 */
type Notice = { message: string; isError?: boolean; undo?: { id: string; isOn: boolean } };

/** The automations of the account, each with its last status, an on/off switch and its links. */
function AutomationList({ initial, onDeleted }: AutomationListProps) {
  const [automations, setAutomations] = useState(initial);
  const [notice, setNotice] = useState<Notice | null>(null);
  // The automation the confirmation is about. It is kept after closing, so the closing dialog
  // still shows its name.
  const [toDelete, setToDelete] = useState<Automation | null>(null);
  const [isConfirming, setConfirming] = useState(false);
  const [isDeleting, setDeleting] = useState(false);

  const setOn = (id: string, isOn: boolean) =>
    setAutomations((list) => list.map((a) => (a.id === id ? { ...a, isOn } : a)));

  /** Shown at once, then sent to the server; put back if the server refuses. */
  const toggle = async (id: string, isOn: boolean, canUndo = true) => {
    const target = automations.find((a) => a.id === id);
    if (!target) return;
    setOn(id, isOn);
    setNotice(null);
    if (await setWorkflowOn(Number(id), isOn)) {
      setNotice(
        canUndo ? { message: `${target.name} is ${isOn ? "on" : "off"}.`, undo: { id, isOn: !isOn } } : null,
      );
    } else {
      setOn(id, !isOn);
      setNotice({ message: `Can't turn ${target.name} ${isOn ? "on" : "off"}. Try again.`, isError: true });
    }
  };

  const confirmDelete = async () => {
    if (!toDelete) return;
    const { id, name } = toDelete;
    setDeleting(true);
    try {
      const status = await deleteWorkflow(Number(id));
      // 404: it was already deleted, from another tab for example.
      if (status === 204 || status === 404) {
        setAutomations((list) => list.filter((a) => a.id !== id));
        setNotice({ message: `${name} was deleted.` });
        onDeleted?.(id);
      } else {
        setNotice({ message: `Can't delete ${name}. Try again.`, isError: true });
      }
    } catch {
      setNotice({ message: "Can't reach the server. Try again.", isError: true });
    } finally {
      setDeleting(false);
      setConfirming(false);
    }
  };

  return (
    <>
      <div aria-live="polite">
        {notice && (
          <div
            className={`flex min-h-16 items-center gap-3 rounded-[10px] border py-2 pr-2 pl-4 text-sm ${
              notice.isError ? "border-danger bg-danger-soft" : "border-accent bg-accent-soft"
            }`}
          >
            <span className={notice.isError ? "text-danger" : "text-accent"}>
              <Icon name={notice.isError ? "failed" : "info"} />
            </span>
            <p className="grow">{notice.message}</p>
            {notice.undo && (
              <button
                className="h-12 rounded-[10px] px-6 font-semibold hover:bg-sunken"
                type="button"
                onClick={() => notice.undo && void toggle(notice.undo.id, notice.undo.isOn, false)}
              >
                Undo
              </button>
            )}
          </div>
        )}
      </div>

      <ul aria-label="Automations" className={surface}>
        {automations.map((automation) => (
          <AutomationRow
            key={automation.id}
            automation={automation}
            onDelete={() => {
              setToDelete(automation);
              setConfirming(true);
            }}
            onToggle={(isOn) => void toggle(automation.id, isOn)}
          />
        ))}
      </ul>

      <ConfirmDialog
        confirmLabel="Delete"
        isOpen={isConfirming}
        isPending={isDeleting}
        title="Delete this automation?"
        onConfirm={() => void confirmDelete()}
        onOpenChange={setConfirming}
      >
        <p>
          <strong>{toDelete?.name}</strong> will stop and be deleted with its steps. This can't be undone.
        </p>
      </ConfirmDialog>
    </>
  );
}

export default AutomationList;
