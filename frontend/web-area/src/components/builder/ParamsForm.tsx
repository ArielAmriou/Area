import { useState } from "react";
import { Description, FieldError, Input, Label, TextArea, TextField } from "@heroui/react";

type Params = Record<string, unknown>;

/** The part of a JSON Schema property the form reads. */
type PropertySchema = {
  type?: string;
  title?: string;
  description?: string;
  maxLength?: number;
  anyOf?: PropertySchema[];
};

type ObjectSchema = { properties?: Record<string, PropertySchema>; required?: string[] };

/** The schema of a property without its `null` choice: `str | None` reads as `str`. */
function nonNull(schema: PropertySchema): PropertySchema {
  const choices = schema.anyOf?.filter((choice) => choice.type !== "null");
  return choices?.length === 1 ? { ...schema, ...choices[0] } : schema;
}

/** Fields typed as text go in a text box; anything else (lists, objects, yes/no) is edited as JSON. */
function kindOf(schema: PropertySchema): "text" | "longText" | "number" | "json" {
  if (schema.type === "string") return (schema.maxLength ?? Infinity) > 200 ? "longText" : "text";
  if (schema.type === "integer" || schema.type === "number") return "number";
  return "json";
}

type FieldProps = {
  name: string;
  schema: PropertySchema;
  isRequired: boolean;
  value: unknown;
  /** undefined removes the parameter, so the server uses its default. */
  onChange: (value: unknown) => void;
};

function JsonField({ name, schema, isRequired, value, onChange }: FieldProps) {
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
      <Label className="text-sm font-semibold">{schema.title ?? name}</Label>
      <Description className="text-sm text-muted">{schema.description ?? "Advanced: JSON value."}</Description>
      <TextArea className="font-mono text-sm" rows={3} />
      <FieldError className="text-sm font-semibold">This isn't valid JSON.</FieldError>
    </TextField>
  );
}

function SchemaField(props: FieldProps) {
  const { name, schema, isRequired, value, onChange } = props;
  const kind = kindOf(schema);
  if (kind === "json") return <JsonField {...props} />;

  const text = value === undefined || value === null ? "" : String(value);
  return (
    <TextField
      fullWidth
      className="gap-2"
      isRequired={isRequired}
      maxLength={schema.maxLength}
      name={name}
      type={kind === "number" ? "number" : "text"}
      value={text}
      onChange={(next) => {
        if (next === "") onChange(undefined);
        else onChange(kind === "number" ? Number(next) : next);
      }}
    >
      <Label className="text-sm font-semibold">{schema.title ?? name}</Label>
      {schema.description && <Description className="text-sm text-muted">{schema.description}</Description>}
      {kind === "longText" ? <TextArea className="text-base" rows={4} /> : <Input className="h-12 text-base" />}
      {schema.maxLength && kind === "longText" && (
        <Description className="text-sm text-muted">
          {text.length} / {schema.maxLength}
        </Description>
      )}
      <FieldError className="text-sm font-semibold" />
    </TextField>
  );
}

type ParamsFormProps = {
  /** JSON Schema of the parameters, from the server's catalogue. */
  schema: ObjectSchema;
  params: Params;
  onChange: (params: Params) => void;
};

/** The settings of a step, built from the JSON Schema of its parameters. */
function ParamsForm({ schema, params, onChange }: ParamsFormProps) {
  const properties = Object.entries(schema.properties ?? {});
  if (properties.length === 0) return <p className="text-sm text-muted">This step has no settings.</p>;

  return (
    <div className="flex flex-col gap-6">
      {properties.map(([name, property]) => (
        <SchemaField
          key={name}
          isRequired={schema.required?.includes(name) ?? false}
          name={name}
          schema={nonNull(property)}
          value={params[name]}
          onChange={(value) => {
            const next = { ...params };
            if (value === undefined) delete next[name];
            else next[name] = value;
            onChange(next);
          }}
        />
      ))}
    </div>
  );
}

export default ParamsForm;
