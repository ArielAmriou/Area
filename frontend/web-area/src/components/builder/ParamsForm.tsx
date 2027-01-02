import { useState } from "react";
import { Description, FieldError, Input, Label, ListBox, Select, TextArea, TextField } from "@heroui/react";
import { useTranslation } from "react-i18next";
import Icon from "../ui/Icon";
import { secondaryButton } from "../ui/styles";

type Params = Record<string, unknown>;

/** The part of a JSON Schema the form reads. */
type Schema = {
  type?: string;
  title?: string;
  description?: string;
  format?: string;
  maxLength?: number;
  minimum?: number;
  maximum?: number;
  maxItems?: number;
  items?: Schema;
  const?: unknown;
  enum?: unknown[];
  anyOf?: Schema[];
  oneOf?: Schema[];
  $ref?: string;
  $defs?: Record<string, Schema>;
  discriminator?: { propertyName: string };
  properties?: Record<string, Schema>;
  required?: string[];
};

/** A `$ref` to the root's `$defs` is replaced by what it points to. */
function resolve(schema: Schema, root: Schema): Schema {
  const name = schema.$ref?.match(/^#\/\$defs\/(.+)$/)?.[1];
  return name && root.$defs?.[name] ? root.$defs[name] : schema;
}

/** The schema of a property without its `null` choice: `str | None` reads as `str`. */
function nonNull(schema: Schema): Schema {
  const choices = schema.anyOf?.filter((choice) => choice.type !== "null");
  return choices?.length === 1 ? { ...schema, ...choices[0] } : schema;
}

type Kind = "text" | "longText" | "number" | "time" | "dateTime" | "choice" | "json";

/** Fields typed as text go in a text box; anything else (lists, objects, yes/no) is edited as JSON. */
function kindOf(schema: Schema): Kind {
  if (schema.enum) return "choice";
  if (schema.type === "string") {
    if (schema.format === "time") return "time";
    if (schema.format === "date-time") return "dateTime";
    return (schema.maxLength ?? 0) > 200 ? "longText" : "text";
  }
  if (schema.type === "integer" || schema.type === "number") return "number";
  return "json";
}

const capitalize = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);

/** The timer's choices, which have a translated name. Other choices show their key. */
const timerVariants = ["minutes", "day", "week", "month", "at", "in"] as const;
type TimerVariant = (typeof timerVariants)[number];
const isTimerVariant = (id: string): id is TimerVariant => (timerVariants as readonly string[]).includes(id);

const pad = (n: number) => String(n).padStart(2, "0");

/** An ISO date with its offset, as the "YYYY-MM-DDTHH:MM" of a local date box. */
function toLocalInput(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

type FieldProps = {
  name: string;
  schema: Schema;
  isRequired: boolean;
  value: unknown;
  /** undefined removes the parameter, so the server uses its default. */
  onChange: (value: unknown) => void;
};

const labelClass = "text-sm font-semibold";
const descriptionClass = "text-sm text-muted";

function JsonField({ name, schema, isRequired, value, onChange }: FieldProps) {
  const { t } = useTranslation();
  const [text, setText] = useState(value === undefined ? "" : JSON.stringify(value, null, 2));
  const [isInvalid, setInvalid] = useState(false);

  return (
    <TextField
      fullWidth
      className="gap-2"
      isInvalid={isInvalid}
      isRequired={isRequired}
      name={name}
      value={text}
      onChange={(next) => {
        setText(next);
        if (next.trim() === "") {
          setInvalid(false);
          onChange(undefined);
          return;
        }
        try {
          onChange(JSON.parse(next));
          setInvalid(false);
        } catch {
          setInvalid(true);
        }
      }}
    >
      <Label className={labelClass}>{schema.title ?? name}</Label>
      <Description className={descriptionClass}>{schema.description ?? t("params.json")}</Description>
      <TextArea className="font-mono text-sm" rows={3} />
      <FieldError className="text-sm font-semibold">{t("params.invalidJson")}</FieldError>
    </TextField>
  );
}

type ChoiceFieldProps = {
  label: string;
  description?: string;
  options: { id: string; name: string }[];
  value: string | undefined;
  onChange: (id: string) => void;
};

function ChoiceField({ label, description, options, value, onChange }: ChoiceFieldProps) {
  const { t } = useTranslation();
  return (
    <Select
      fullWidth
      className="gap-2"
      placeholder={t("common.choose")}
      value={value ?? null}
      onChange={(key) => {
        if (key !== null) onChange(String(key));
      }}
    >
      <Label className={labelClass}>{label}</Label>
      {description && <Description className={descriptionClass}>{description}</Description>}
      <Select.Trigger className="h-12">
        <Select.Value />
        <Select.Indicator />
      </Select.Trigger>
      <Select.Popover>
        <ListBox>
          {options.map((option) => (
            <ListBox.Item key={option.id} id={option.id} textValue={option.name}>
              {option.name}
              <ListBox.ItemIndicator />
            </ListBox.Item>
          ))}
        </ListBox>
      </Select.Popover>
    </Select>
  );
}

function SchemaField(props: FieldProps) {
  const { name, schema, isRequired, value, onChange } = props;
  const kind = kindOf(schema);
  const label = schema.title ?? name;
  if (kind === "json") return <JsonField {...props} />;
  if (kind === "choice") {
    return (
      <ChoiceField
        description={schema.description}
        label={label}
        options={(schema.enum ?? []).map((option) => ({ id: String(option), name: capitalize(String(option)) }))}
        value={value === undefined ? undefined : String(value)}
        onChange={onChange}
      />
    );
  }

  let text = value === undefined || value === null ? "" : String(value);
  // The server sends a time as "HH:MM:SS"; the time box shows "HH:MM".
  if (kind === "time") text = text.slice(0, 5);
  if (kind === "dateTime") text = text && toLocalInput(text);

  const inputType = { number: "number", time: "time", dateTime: "datetime-local" }[kind as string] ?? "text";

  return (
    <TextField
      fullWidth
      className="gap-2"
      isRequired={isRequired}
      maxLength={schema.maxLength}
      name={name}
      type={inputType}
      value={text}
      onChange={(next) => {
        if (next === "") onChange(undefined);
        else if (kind === "number") onChange(Number(next));
        // The date box gives a local time: the server needs it with its offset.
        else if (kind === "dateTime") onChange(new Date(next).toISOString());
        else onChange(next);
      }}
    >
      <Label className={labelClass}>{label}</Label>
      {schema.description && <Description className={descriptionClass}>{schema.description}</Description>}
      {kind === "longText" ? (
        <TextArea className="text-base" rows={4} />
      ) : (
        <Input className="h-12 text-base" max={schema.maximum} min={schema.minimum} />
      )}
      {schema.maxLength && kind === "longText" && (
        <Description className={descriptionClass}>
          {text.length} / {schema.maxLength}
        </Description>
      )}
      <FieldError className="text-sm font-semibold" />
    </TextField>
  );
}

/** The schema of the items of a list of objects (the `else if` of a condition), or nothing. */
function objectItems(schema: Schema, root: Schema): Schema | undefined {
  if (schema.type !== "array" || !schema.items) return undefined;
  const items = resolve(schema.items, root);
  return items.properties ? items : undefined;
}

type ListFieldProps = Omit<FieldProps, "isRequired"> & { items: Schema; root: Schema };

/** A list of objects: one group of fields per item, which can be removed, and a button to add one. */
function ListField({ name, schema, items, root, value, onChange }: ListFieldProps) {
  const { t } = useTranslation();
  const list = Array.isArray(value) ? (value as Params[]) : [];
  const label = schema.title ?? name;
  // An empty list is removed, so the server uses its default.
  const set = (next: Params[]) => onChange(next.length > 0 ? next : undefined);
  const isFull = schema.maxItems !== undefined && list.length >= schema.maxItems;

  return (
    <fieldset className="flex flex-col gap-3">
      <legend className={labelClass}>{label}</legend>
      {schema.description && <p className={descriptionClass}>{schema.description}</p>}
      {list.map((item, i) => (
        // Items have no id of their own: their place is their identity, as on the server.
        <div key={i} className="flex flex-col gap-4 rounded-[10px] border-2 border-edge p-4">
          <div className="flex items-center justify-between">
            <span className={labelClass}>
              {label} {i + 1}
            </span>
            <button
              aria-label={t("params.removeItem", { label, number: i + 1 })}
              className="tip-end inline-grid size-12 place-items-center rounded-[10px] text-danger hover:bg-sunken"
              data-tip={t("params.remove")}
              type="button"
              onClick={() => set(list.filter((_, j) => j !== i))}
            >
              <Icon name="trash" />
            </button>
          </div>
          <Fields
            params={item}
            root={root}
            schema={items}
            onChange={(next) => set(list.map((old, j) => (j === i ? next : old)))}
          />
        </div>
      ))}
      <button
        className={`${secondaryButton} flex items-center justify-center gap-2 px-6 disabled:opacity-50`}
        disabled={isFull}
        type="button"
        onClick={() => set([...list, {}])}
      >
        <Icon name="plus" />
        {t("params.addItem", { label })}
      </button>
    </fieldset>
  );
}

type FieldsProps = {
  schema: Schema;
  root: Schema;
  params: Params;
  /** A property not to show, such as the one that picks the variant. */
  hidden?: string;
  onChange: (params: Params) => void;
};

function Fields({ schema, root, params, hidden, onChange }: FieldsProps) {
  const { t } = useTranslation();
  const properties = Object.entries(schema.properties ?? {}).filter(([name]) => name !== hidden);
  if (properties.length === 0) return <p className="text-sm text-muted">{t("params.noSettings")}</p>;

  return properties.map(([name, property]) => {
    const field = nonNull(resolve(property, root));
    const onFieldChange = (value: unknown) => {
      const next = { ...params };
      if (value === undefined) delete next[name];
      else next[name] = value;
      onChange(next);
    };
    const items = objectItems(field, root);
    if (items) {
      return (
        <ListField
          key={name}
          items={items}
          name={name}
          root={root}
          schema={field}
          value={params[name]}
          onChange={onFieldChange}
        />
      );
    }
    return (
      <SchemaField
        key={name}
        isRequired={schema.required?.includes(name) ?? false}
        name={name}
        schema={field}
        value={params[name]}
        onChange={onFieldChange}
      />
    );
  });
}

/**
 * Parameters that come in several shapes, told apart by one property (`{"type": "day", …}`): a
 * choice of the shape, then its own fields.
 */
function VariantFields({ schema, params, onChange }: { schema: Schema; params: Params; onChange: (p: Params) => void }) {
  const { t } = useTranslation();
  const key = schema.discriminator?.propertyName ?? "type";
  const variants = (schema.oneOf ?? []).map((variant) => resolve(variant, schema));
  const idOf = (variant: Schema) => String(variant.properties?.[key]?.const ?? "");
  const current = variants.find((variant) => idOf(variant) === params[key]);

  return (
    <>
      <ChoiceField
        label={t("params.when")}
        options={variants.map((variant) => {
          const id = idOf(variant);
          return { id, name: isTimerVariant(id) ? t(`params.${id}`) : id };
        })}
        value={current && idOf(current)}
        onChange={(id) => {
          const variant = variants.find((v) => idOf(v) === id);
          const next: Params = { [key]: id };
          // A time of day is read in a timezone: the browser's own is a good start.
          if (variant?.properties?.timezone) next.timezone = Intl.DateTimeFormat().resolvedOptions().timeZone;
          onChange(next);
        }}
      />
      {current && <Fields hidden={key} params={params} root={schema} schema={current} onChange={onChange} />}
    </>
  );
}

type ParamsFormProps = {
  /** JSON Schema of the parameters, from the server's catalogue. */
  schema: Schema;
  params: Params;
  onChange: (params: Params) => void;
};

/** The settings of a step, built from the JSON Schema of its parameters. */
function ParamsForm({ schema, params, onChange }: ParamsFormProps) {
  return (
    <div className="flex flex-col gap-6">
      {schema.oneOf ? (
        <VariantFields params={params} schema={schema} onChange={onChange} />
      ) : (
        <Fields params={params} root={schema} schema={schema} onChange={onChange} />
      )}
    </div>
  );
}

export default ParamsForm;
