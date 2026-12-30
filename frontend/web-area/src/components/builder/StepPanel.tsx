import { Label, ListBox, Select } from "@heroui/react";
import type { CatalogItem } from "../../api/automations";
import { serviceLook } from "../../api/services";
import { Tile } from "../automations/ServiceFlow";
import Icon from "../ui/Icon";
import { surface } from "../ui/styles";
import ParamsForm from "./ParamsForm";

export type Step = { id: string; type: string; params: Record<string, unknown> };

/** A placeholder shown as code in the hint. */
const code = "rounded-[4px] bg-surface px-1 font-mono text-[13px] text-foreground";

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

type StepPanelProps = {
  step: Step;
  /** "When" for the trigger, "Then" for a REAction. */
  kind: "When" | "Then";
  number: number;
  /** What the step can do: the triggers or the REActions of the catalogue. */
  items: CatalogItem[];
  /** The server's reason when it refused this step. */
  error?: string;
  onChange: (step: Step) => void;
  onDelete: () => void;
  onClose: () => void;
};

const texts = {
  When: {
    empty: "Choose what starts it",
    choice: "What starts the automation",
    footer: "Without it, the automation never runs.",
    delete: "Remove the trigger",
  },
  Then: {
    empty: "Choose an action",
    choice: "What the step does",
    footer: "The steps below it run after it.",
    delete: "Delete the step",
  },
};

/** Settings of a step (the trigger or a REAction): what it does, then its parameters. */
function StepPanel({ step, kind, number, items, error, onChange, onDelete, onClose }: StepPanelProps) {
  const item = items.find((candidate) => candidate.key === step.type);
  const text = texts[kind];

  return (
    <aside aria-labelledby="panel-title" className={panelClass}>
      <PanelHeader item={item} kind={kind} number={number} title={item?.name ?? text.empty} onClose={onClose} />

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
        <Label className="text-sm font-semibold">{text.choice}</Label>
        <Select.Trigger className="h-12">
          <Select.Value />
          <Select.Indicator />
        </Select.Trigger>
        <Select.Popover>
          <ListBox>
            {items.map((candidate) => (
              <ListBox.Item key={candidate.key} id={candidate.key} textValue={candidate.name}>
                {serviceLook(candidate.service).name} · {candidate.name}
                <ListBox.ItemIndicator />
              </ListBox.Item>
            ))}
          </ListBox>
        </Select.Popover>
      </Select>

      {item && (
        <>
          <p className="-mt-3 text-sm text-muted">{item.description}</p>
          {kind === "Then" && (
            <div className="flex items-start gap-2 rounded-[10px] bg-sunken p-3 text-sm text-muted">
              <Icon small name="info" />
              <p>
                To use what the step just above gives, write <code className={code}>{"{{previous.name}}"}</code> in a
                field, with the name of one of its values, or <code className={code}>{"{{previous_node}}"}</code> for
                all of them. After a timer: <code className={code}>{"{{previous.date}}"}</code>. What started the
                automation: <code className={code}>{"{{trigger.name}}"}</code>. Steps below this one can use what it
                gives with <code className={code}>{`{{nodes.${step.id}.name}}`}</code>.
              </p>
            </div>
          )}
          {/* key: a new step or action starts its fields from scratch. */}
          <ParamsForm
            key={`${step.id}-${step.type}`}
            params={step.params}
            schema={item.params_schema}
            onChange={(params) => onChange({ ...step, params })}
          />
        </>
      )}

      <div className="flex min-h-15 items-center justify-between border-t border-separator pt-3">
        <span className="text-sm text-muted">{text.footer}</span>
        {/* An empty trigger has nothing to remove. */}
        {(kind === "Then" || item) && (
          <button
            aria-label={kind === "When" ? text.delete : `Delete step ${number}`}
            className="tip-end inline-grid size-12 place-items-center rounded-[10px] text-danger hover:bg-sunken"
            data-tip={text.delete}
            type="button"
            onClick={onDelete}
          >
            <Icon name="trash" />
          </button>
        )}
      </div>
    </aside>
  );
}

export default StepPanel;
