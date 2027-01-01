import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { Description, Label, ListBox, Select, TextArea, TextField } from "@heroui/react";
import { useTranslation } from "react-i18next";
import { listModels, listProviders, type AIProvider, type ModelsResult } from "../../api/ai";
import Icon from "../ui/Icon";
import ProviderLogo from "../ui/ProviderLogo";
import { insertAt, modelOptions, type PlaceholderOption } from "./aiNode";

type Params = Record<string, unknown>;

const labelClass = "text-sm font-semibold";
const descriptionClass = "text-sm text-muted";

const text = (value: unknown) => (typeof value === "string" ? value : "");

/** Why a list could not be loaded, with a button to try again. */
function LoadError({ message, onRetry }: { message: string; onRetry: () => void }) {
  const { t } = useTranslation();
  return (
    <div className="flex flex-wrap items-center justify-between gap-2">
      <p className="flex min-w-0 flex-1 items-start gap-1.5 text-sm font-semibold text-danger" role="alert">
        <Icon small name="failed" />
        {message}
      </p>
      <button
        className="inline-flex h-10 items-center gap-2 rounded-[10px] border-2 border-edge px-4 text-sm font-semibold hover:bg-sunken"
        type="button"
        onClick={onRetry}
      >
        <Icon small name="retry" />
        {t("ai.retry")}
      </button>
    </div>
  );
}

function ProviderField({ value, onChange }: { value: string; onChange: (provider: string) => void }) {
  const { t } = useTranslation();
  const [attempt, setAttempt] = useState(0);
  // undefined while loading, null when the list can't be loaded.
  const [providers, setProviders] = useState<AIProvider[] | null | undefined>(undefined);

  useEffect(() => {
    let ignore = false;
    listProviders().then((result) => {
      if (!ignore) setProviders(result);
    });
    return () => {
      ignore = true;
    };
  }, [attempt]);

  const listed = providers ?? [];
  // The saved provider stays on screen while the list loads, or if it is not in it.
  const options =
    value && !listed.some((provider) => provider.key === value) ? [{ key: value, name: value }, ...listed] : listed;

  return (
    <div className="flex flex-col gap-2">
      <Select
        fullWidth
        isRequired
        className="gap-2"
        isDisabled={!providers}
        placeholder={providers === undefined ? t("common.loading") : t("common.choose")}
        value={value || null}
        onChange={(key) => {
          if (key !== null && key !== value) onChange(String(key));
        }}
      >
        <Label className={labelClass}>{t("ai.provider")}</Label>
        <Select.Trigger className="h-12">
          <Select.Value />
          <Select.Indicator />
        </Select.Trigger>
        <Select.Popover>
          <ListBox>
            {options.map((provider) => (
              <ListBox.Item key={provider.key} id={provider.key} textValue={provider.name}>
                <span className="flex items-center gap-2">
                  <ProviderLogo provider={provider.key} />
                  {provider.name}
                </span>
                <ListBox.ItemIndicator />
              </ListBox.Item>
            ))}
          </ListBox>
        </Select.Popover>
      </Select>
      {providers === null && (
        <LoadError
          message={t("ai.providersError")}
          onRetry={() => {
            setProviders(undefined);
            setAttempt(attempt + 1);
          }}
        />
      )}
    </div>
  );
}

type ModelFieldProps = { provider: string; value: string; onChange: (model: string) => void };

/** Mounted again for each provider (`key`), so a late answer for the previous one is ignored. */
function ModelField({ provider, value, onChange }: ModelFieldProps) {
  const { t } = useTranslation();
  const [attempt, setAttempt] = useState(0);
  const [result, setResult] = useState<ModelsResult | undefined>(undefined);

  useEffect(() => {
    if (!provider) return;
    let ignore = false;
    listModels(provider).then((answer) => {
      if (!ignore) setResult(answer);
    });
    return () => {
      ignore = true;
    };
  }, [provider, attempt]);

  const isLoading = provider !== "" && result === undefined;
  const listed = result?.ok ? result.models : [];
  const models = listed.map((model) => model.id);
  const paidOnly = new Set(listed.filter((model) => model.paid_only).map((model) => model.id));
  const options = modelOptions(models, value || undefined);

  let error: string | undefined;
  if (result && !result.ok) {
    if (result.status === 503) error = t("ai.noKey");
    else if (result.status === 502) error = t("ai.providerError");
    else error = result.status === null ? t("common.cantReach") : t("common.somethingWrong");
  }

  let hint: string | undefined;
  if (!provider) hint = t("ai.chooseProviderFirst");
  else if (isLoading) hint = t("ai.loadingModels");
  else if (result?.ok && models.length === 0) hint = t("ai.noModels");
  else if (result?.ok && value && !models.includes(value)) hint = t("ai.modelGone");

  return (
    <div className="flex flex-col gap-2">
      <Select
        fullWidth
        isRequired
        className="gap-2"
        isDisabled={!result?.ok || options.length === 0}
        placeholder={isLoading ? t("common.loading") : t("common.choose")}
        value={value || null}
        onChange={(key) => {
          if (key !== null) onChange(String(key));
        }}
      >
        <Label className={labelClass}>{t("ai.model")}</Label>
        {/* Grows with its content: a model can carry a note under its id. */}
        <Select.Trigger className="min-h-12">
          <Select.Value className="min-w-0" />
          <Select.Indicator />
        </Select.Trigger>
        <Select.Popover>
          <ListBox>
            {options.map((model) => (
              <ListBox.Item key={model} id={model} textValue={model}>
                <span className="flex min-w-0 flex-col">
                  <span className="break-all">{model}</span>
                  {paidOnly.has(model) && <span className="text-xs text-muted">{t("ai.paidOnly")}</span>}
                </span>
                <ListBox.ItemIndicator />
              </ListBox.Item>
            ))}
          </ListBox>
        </Select.Popover>
      </Select>
      {/* Always rendered, so screen readers announce what appears in it; no gap while empty. */}
      <p className={`${descriptionClass} empty:-mt-2`} role="status">
        {hint}
      </p>
      {error && (
        <LoadError
          message={error}
          onRetry={() => {
            setResult(undefined);
            setAttempt(attempt + 1);
          }}
        />
      )}
    </div>
  );
}

type PromptFieldProps = {
  value: string;
  maxLength: number;
  placeholders: PlaceholderOption[];
  onChange: (prompt: string) => void;
};

function PromptField({ value, maxLength, placeholders, onChange }: PromptFieldProps) {
  const { t } = useTranslation();
  const ref = useRef<HTMLTextAreaElement>(null);
  // Where to put the caret once the inserted text is on screen.
  const caret = useRef<number | null>(null);

  // A text box never focused has its caret at the start: an insertion goes at the end instead.
  useLayoutEffect(() => {
    const field = ref.current;
    field?.setSelectionRange(field.value.length, field.value.length);
  }, []);

  useLayoutEffect(() => {
    if (caret.current === null) return;
    ref.current?.focus();
    ref.current?.setSelectionRange(caret.current, caret.current);
    caret.current = null;
  }, [value]);

  const insert = (token: string) => {
    const field = ref.current;
    if (!field) return;
    const result = insertAt(value, token, field.selectionStart, field.selectionEnd, maxLength);
    if (!result) return;
    // Same text: no new render to wait for before placing the caret.
    if (result.text === value) {
      field.focus();
      field.setSelectionRange(result.caret, result.caret);
      return;
    }
    caret.current = result.caret;
    onChange(result.text);
  };

  const labelOf = ({ field, step }: PlaceholderOption) =>
    t("ai.valueOf", {
      source: step === 1 ? t("ai.fromTrigger") : t("ai.fromStep", { number: step }),
      value: t(`ai.value.${field}`),
    });

  return (
    <div className="flex flex-col gap-2">
      <TextField
        fullWidth
        isRequired
        className="gap-2"
        maxLength={maxLength}
        name="prompt"
        value={value}
        onChange={onChange}
      >
        <Label className={labelClass}>{t("ai.prompt")}</Label>
        <Description className={descriptionClass}>{t("ai.promptHint")}</Description>
        <TextArea ref={ref} className="text-base" rows={6} />
        <Description className={descriptionClass}>
          {value.length} / {maxLength}
        </Description>
      </TextField>
      {placeholders.length > 0 && (
        <div aria-labelledby="ai-insert" className="flex flex-col gap-2" role="group">
          <span className={labelClass} id="ai-insert">
            {t("ai.insert")}
          </span>
          <div className="flex max-h-72 flex-wrap gap-2 overflow-y-auto p-1">
            {placeholders.map((option) => (
              <button
                key={option.token}
                className="inline-flex min-h-9 items-center gap-1 rounded-[10px] border-2 border-edge bg-surface px-2 text-left text-[13px] font-semibold hover:bg-sunken disabled:opacity-50"
                disabled={value.length + option.token.length > maxLength}
                title={option.token}
                type="button"
                onClick={() => insert(option.token)}
              >
                <Icon small name="plus" />
                {labelOf(option)}
              </button>
            ))}
          </div>
          {placeholders.some((option) => option.field === "date") && (
            <p className={descriptionClass}>{t("ai.manualRunHint", { button: t("editor.runNow"), value: t("ai.value.fired_at") })}</p>
          )}
        </div>
      )}
    </div>
  );
}

type AiFormProps = {
  params: Params;
  /** Longest prompt the server accepts, from the schema of the REAction. */
  maxLength: number;
  /** What can be inserted in the prompt: the values of the steps above. */
  placeholders: PlaceholderOption[];
  onChange: (params: Params) => void;
};

/** The settings of the AI node: the provider, one of its models, then the prompt. */
function AiForm({ params, maxLength, placeholders, onChange }: AiFormProps) {
  const provider = text(params.provider);
  const prompt = text(params.prompt);
  // A model belongs to a provider: a new provider drops it, the prompt is kept.
  const chooseProvider = (next: string) => {
    const kept: Params = { ...params, provider: next };
    delete kept.model;
    onChange(kept);
  };

  return (
    <div className="flex flex-col gap-6">
      <ProviderField value={provider} onChange={chooseProvider} />
      <ModelField
        key={provider}
        provider={provider}
        value={text(params.model)}
        onChange={(model) => onChange({ ...params, model })}
      />
      <PromptField
        maxLength={maxLength}
        placeholders={placeholders}
        value={prompt}
        onChange={(next) => {
          const updated: Params = { ...params, prompt: next };
          // An empty prompt is a missing one for the server.
          if (next === "") delete updated.prompt;
          onChange(updated);
        }}
      />
    </div>
  );
}

export default AiForm;
