import { Label, ListBox, Select } from "@heroui/react";
import type { CatalogItem } from "../../api/automations";
import { serviceLook } from "../../api/services";
import { Tile } from "../automations/ServiceFlow";
import Icon from "../ui/Icon";
import { surface } from "../ui/styles";
import ParamsForm from "./ParamsForm";

export type Step = { id: string; type: string; params: Record<string, unknown> };

const panelClass = `${surface} flex flex-col gap-6 p-6 max-sm:p-4`;

type PanelHeaderProps = { kind: string; number: number; title: string; item?: CatalogItem; onClose: () => void };

function PanelHeader({ kind, number, title, item, onClose }: PanelHeaderProps) {
  return (
    <div className="flex items-start justify-between gap-4">
      <div className="flex items-center gap-2">
        {item && <Tile step={serviceLook(item.service).tile} />}
        <div className="flex flex-col">
          <span className="text-[13px] leading-4.5 font-semibold text-muted">
            <b className="font-bold text-foreground">{kind}</b> · step {number}
          </span>
          <h2 className="text-[17px] leading-6 font-semibold tracking-tight" id="panel-title">
            {title}
          </h2>
        </div>
      </div>
      <button
        aria-label="Close the settings"
        className="tip-end inline-grid size-12 shrink-0 place-items-center rounded-[10px] hover:bg-sunken"
        data-tip="Close"
        type="button"
        onClick={onClose}
      >
        <Icon name="close" />
      </button>
    </div>
  );
}

/** Settings of the trigger. The server can't store one in a workflow yet. */
export function TriggerPanel({ onClose }: { onClose: () => void }) {
  return (
    <aside aria-labelledby="panel-title" className={panelClass}>
      <PanelHeader kind="When" number={1} title="What starts it" onClose={onClose} />
      <p className="text-sm text-muted">
        Choosing what starts an automation isn't available yet: the server can't save it in an automation for now.
      </p>
    </aside>
  );
}

type StepPanelProps = {
  step: Step;
  number: number;
  reactions: CatalogItem[];
  /** The server's reason when it refused this step. */
  error?: string;
  onChange: (step: Step) => void;
  onDelete: () => void;
  onClose: () => void;
};

/** Settings of a REAction step: what it does, then its parameters. */
function StepPanel({ step, number, reactions, error, onChange, onDelete, onClose }: StepPanelProps) {
  const item = reactions.find((reaction) => reaction.key === step.type);

  return (
    <aside aria-labelledby="panel-title" className={panelClass}>
      <PanelHeader item={item} kind="Then" number={number} title={item?.name ?? "Choose an action"} onClose={onClose} />

      {error && (
        <p className="flex items-start gap-1.5 text-sm font-semibold text-danger" role="alert">
          <Icon small name="failed" />
          {error}
        </p>
      )}

      <Select
        fullWidth
        className="gap-2"
        placeholder="Choose…"
        value={step.type || null}
        onChange={(key) => onChange({ ...step, type: String(key ?? ""), params: {} })}
      >
        <Label className="text-sm font-semibold">What the step does</Label>
        <Select.Trigger className="h-12">
          <Select.Value />
          <Select.Indicator />
        </Select.Trigger>
        <Select.Popover>
          <ListBox>
            {reactions.map((reaction) => (
              <ListBox.Item key={reaction.key} id={reaction.key} textValue={reaction.name}>
                {serviceLook(reaction.service).name} · {reaction.name}
                <ListBox.ItemIndicator />
              </ListBox.Item>
            ))}
          </ListBox>
        </Select.Popover>
      </Select>

      {item && (
        <>
          <p className="-mt-3 text-sm text-muted">{item.description}</p>
          {/* key: a new step or action starts its fields from scratch. */}
          <ParamsForm
            key={`${step.id}-${step.type}`}
            params={step.params}
            schema={item.params_schema}
            onChange={(params) => onChange({ ...step, params })}
          />
        </>
      )}

      <div className="flex items-center justify-between border-t border-separator pt-3">
        <span className="text-sm text-muted">Steps run from top to bottom.</span>
        <button
          aria-label={`Delete step ${number}`}
          className="tip-end inline-grid size-12 place-items-center rounded-[10px] text-danger hover:bg-sunken"
          data-tip="Delete the step"
          type="button"
          onClick={onDelete}
        >
          <Icon name="trash" />
        </button>
      </div>
    </aside>
  );
}

export default StepPanel;
