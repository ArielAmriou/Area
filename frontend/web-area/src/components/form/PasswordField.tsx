import { useState, type ReactNode } from "react";
import { Button, Description, FieldError, InputGroup, Label, TextField } from "@heroui/react";
import { useTranslation } from "react-i18next";

function EyeIcon({ crossed }: { crossed: boolean }) {
  return (
    <svg aria-hidden="true" className="size-6" fill="none" stroke="currentColor" strokeWidth={2} viewBox="0 0 24 24">
      <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z" strokeLinejoin="round" />
      <circle cx="12" cy="12" r="3" />
      {crossed && <path d="M3 3l18 18" strokeLinecap="round" />}
    </svg>
  );
}

type PasswordFieldProps = {
  label: string;
  name: string;
  /** Shown on the right of the label, such as a link. */
  labelAside?: ReactNode;
  /** Shown under the label, such as the password rules. */
  hint?: string;
  validate?: (value: string) => string | null;
  onChange?: (value: string) => void;
  autoComplete: "current-password" | "new-password";
};

function PasswordField({ label, name, labelAside, hint, validate, onChange, autoComplete }: PasswordFieldProps) {
  const { t } = useTranslation();
  const [isVisible, setVisible] = useState(false);

  return (
    <TextField isRequired fullWidth className="gap-2" name={name} validate={validate} onChange={onChange}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <Label className="text-sm font-semibold">{label}</Label>
        {labelAside}
      </div>
      {hint && <Description className="-mt-1 text-sm text-muted">{hint}</Description>}
      <InputGroup fullWidth className="h-12">
        <InputGroup.Input
          autoComplete={autoComplete}
          className="text-base"
          type={isVisible ? "text" : "password"}
        />
        <InputGroup.Suffix className="border-0 pe-0.5">
          <Button
            isIconOnly
            aria-label={isVisible ? t("auth.hidePassword") : t("auth.showPassword")}
            aria-pressed={isVisible}
            className="size-11 rounded-[10px]"
            variant="ghost"
            onPress={() => setVisible(!isVisible)}
          >
            <EyeIcon crossed={isVisible} />
          </Button>
        </InputGroup.Suffix>
      </InputGroup>
      <FieldError className="text-sm font-semibold" />
    </TextField>
  );
}

export default PasswordField;
