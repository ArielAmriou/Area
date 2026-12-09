import { useState, type ReactNode } from "react";
import { Button, FieldError, InputGroup, Label, TextField } from "@heroui/react";

function EyeIcon({ crossed }: { crossed: boolean }) {
  return (
    <svg aria-hidden="true" className="size-5" fill="none" stroke="currentColor" strokeWidth={1.8} viewBox="0 0 24 24">
      <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z" strokeLinejoin="round" />
      <circle cx="12" cy="12" r="3" />
      {crossed && <path d="M3 3l18 18" strokeLinecap="round" />}
    </svg>
  );
}

type PasswordFieldProps = {
  label: string;
  name: string;
  validate?: (value: string) => string | null;
  description?: ReactNode;
  onChange?: (value: string) => void;
  autoComplete: "current-password" | "new-password";
};

function PasswordField({ label, name, validate, description, onChange, autoComplete }: PasswordFieldProps) {
  const [isVisible, setVisible] = useState(false);

  return (
    <TextField isRequired fullWidth name={name} validate={validate} onChange={onChange}>
      <Label>{label}</Label>
      <InputGroup fullWidth>
        <InputGroup.Input autoComplete={autoComplete} placeholder="••••••••" type={isVisible ? "text" : "password"} />
        <InputGroup.Suffix className="pe-0">
          <Button
            isIconOnly
            aria-label={isVisible ? "Hide password" : "Show password"}
            size="sm"
            variant="ghost"
            onPress={() => setVisible(!isVisible)}
          >
            <EyeIcon crossed={isVisible} />
          </Button>
        </InputGroup.Suffix>
      </InputGroup>
      {description}
      <FieldError />
    </TextField>
  );
}

export default PasswordField;
