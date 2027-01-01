import { Label, ListBox, Select } from "@heroui/react";
import { Trans, useTranslation } from "react-i18next";
import type { CatalogItem } from "../../api/automations";
import { serviceLook } from "../../api/services";
import { Tile } from "../automations/ServiceFlow";
import Icon from "../ui/Icon";
import { surface } from "../ui/styles";
import AiForm from "./AiForm";
import { AI_REACTION, type PlaceholderOption } from "./aiNode";
import ParamsForm from "./ParamsForm";

export type Step = { id: string; type: string; params: Record<string, unknown> };

/** A placeholder shown as code in the hint. */
const code = "rounded-[4px] bg-surface px-1 font-mono text-[13px] text-foreground";

const panelClass = `${surface} flex flex-col gap-6 p-6 max-sm:p-4`;

type PanelHeaderProps = { kind: "When" | "Then"; number: number; title: string; item?: CatalogItem; onClose: () => void };

function PanelHeader({ kind, number, title, item, onClose }: PanelHeaderProps) {
  const { t } = useTranslation();
  return (
    <div className="flex items-start justify-between gap-4">
      <div className="flex items-center gap-2">
        {item && <Tile step={serviceLook(item.service).tile} />}
        <div className="flex flex-col">
          <span className="text-[13px] leading-4.5 font-semibold text-muted">
            <b className="font-bold text-foreground">{kind === "When" ? t("step.when") : t("step.then")}</b> ·{" "}
            {t("step.number", { number })}
          </span>
          <h2 className="text-[17px] leading-6 font-semibold tracking-tight" id="panel-title">
            {title}
          </h2>
        </div>
      </div>
      <button
        aria-label={t("step.close")}
        className="tip-end inline-grid size-12 shrink-0 place-items-center rounded-[10px] hover:bg-sunken"
        data-tip={t("step.closeTip")}
        type="button"
        onClick={onClose}
      >
        <Icon name="close" />
      </button>
    </div>
  );
}

/** The longest prompt of the AI node, as its schema says. */
function promptMaxLength(item: CatalogItem): number {
  const schema = item.params_schema as { properties?: { prompt?: { maxLength?: number } } };
  return schema.properties?.prompt?.maxLength ?? 32000;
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
  /** What the prompt of an AI node can take from the steps above. */
  placeholders?: PlaceholderOption[];
  onChange: (step: Step) => void;
  onDelete: () => void;
  onClose: () => void;
};

/** Settings of a step (the trigger or a REAction): what it does, then its parameters. */
function StepPanel(props: StepPanelProps) {
  const { step, kind, number, items, error, placeholders = [], onChange, onDelete, onClose } = props;
  const { t } = useTranslation();
  const item = items.find((candidate) => candidate.key === step.type);
  const text =
    kind === "When"
      ? {
          empty: t("editor.chooseTrigger"),
          choice: t("step.whenChoice"),
          footer: t("step.whenFooter"),
          delete: t("step.whenDelete"),
        }
      : {
          empty: t("editor.chooseAction"),
          choice: t("step.thenChoice"),
          footer: t("step.thenFooter"),
          delete: t("step.thenDelete"),
        };

  return (
    <aside aria-labelledby="panel-title" className={panelClass}>
      <PanelHeader item={item} kind={kind} number={number} title={!item ? text.empty : item.key === AI_REACTION ? t("ai.node") : item.name} onClose={onClose} />

      {error && (
        <p className="flex items-start gap-1.5 text-sm font-semibold text-danger" role="alert">
          <Icon small name="failed" />
          {error}
        </p>
      )}

      <Select
        fullWidth
        className="gap-2"
        placeholder={t("common.choose")}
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
            {items.map((candidate) => {
              const label =
                candidate.key === AI_REACTION
                  ? t("ai.node")
                  : `${serviceLook(candidate.service).name} · ${candidate.name}`;
              return (
                <ListBox.Item
                  key={candidate.key}
                  id={candidate.key}
                  textValue={candidate.key === AI_REACTION ? label : candidate.name}
                >
                  {label}
                  <ListBox.ItemIndicator />
                </ListBox.Item>
              );
            })}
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
                {/* The placeholders are the children of the tags, so i18next never reads their braces. */}
                <Trans
                  components={{
                    previous: <code className={code}>{"{{previous.name}}"}</code>,
                    previousNode: <code className={code}>{"{{previous_node}}"}</code>,
                    date: <code className={code}>{"{{previous.date}}"}</code>,
                    trigger: <code className={code}>{"{{trigger.name}}"}</code>,
                    nodes: <code className={code}>{`{{nodes.${step.id}.name}}`}</code>,
                  }}
                  i18nKey="step.hint"
                />
              </p>
            </div>
          )}
          {/* key: a new step or action starts its fields from scratch. */}
          {item.key === AI_REACTION ? (
            <AiForm
              key={step.id}
              maxLength={promptMaxLength(item)}
              params={step.params}
              placeholders={placeholders}
              onChange={(params) => onChange({ ...step, params })}
            />
          ) : (
            <ParamsForm
              key={`${step.id}-${step.type}`}
              params={step.params}
              schema={item.params_schema}
              onChange={(params) => onChange({ ...step, params })}
            />
          )}
        </>
      )}

      <div className="flex min-h-15 items-center justify-between border-t border-separator pt-3">
        <span className="text-sm text-muted">{text.footer}</span>
        {/* An empty trigger has nothing to remove. */}
        {(kind === "Then" || item) && (
          <button
            aria-label={kind === "When" ? text.delete : t("step.deleteNumber", { number })}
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
