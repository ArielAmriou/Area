import { useState, type SyntheticEvent } from "react";
import { Button, FieldError, Form, Input, Label, TextField } from "@heroui/react";
import { useTranslation } from "react-i18next";
import { Link as RouterLink, useNavigate } from "react-router";
import { login, register } from "../../api/auth";
import AuthLayout from "../../components/layout/AuthLayout";
import FormAlert from "../../components/form/FormAlert";
import GoogleIcon from "../../components/ui/GoogleIcon";
import OrDivider from "../../components/form/OrDivider";
import PasswordField from "../../components/form/PasswordField";
import { primaryButton, secondaryButton } from "../../components/ui/styles";

// Same limits as the server's UserCreate schema, checked here only to answer faster.
const MIN_PASSWORD_LENGTH = 8;
const MAX_PASSWORD_LENGTH = 128;

function Register() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [isPending, setPending] = useState(false);

  const onSubmit = async (e: SyntheticEvent<HTMLFormElement>) => {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    const email = String(form.get("email"));
    const password = String(form.get("password"));
    setError(null);
    setFieldErrors({});
    setPending(true);
    try {
      const status = await register(email, password);
      if (status === 201) {
        // Log the new account in straight away; if that fails, let the person do it.
        navigate((await login(email, password)) === 200 ? "/" : "/login");
        return;
      }
      if (status === 409) setFieldErrors({ email: t("auth.emailTaken") });
      else if (status === 422) setError(t("auth.checkFields"));
      else setError(t("common.somethingWrong"));
    } catch {
      setError(t("common.cantReach"));
    } finally {
      setPending(false);
    }
  };

  return (
    <AuthLayout title={t("auth.registerTitle")}>
      <Button
        fullWidth
        className={secondaryButton}
        variant="outline"
        onPress={() => {
          // TODO: start the Google OAuth flow once the server exposes it.
        }}
      >
        <GoogleIcon />
        {t("auth.google")}
      </Button>

      <OrDivider />

      <Form className="flex flex-col gap-6" validationErrors={fieldErrors} onSubmit={onSubmit}>
        {error && <FormAlert message={error} />}

        <TextField isRequired fullWidth className="gap-2" name="email" type="email">
          <Label className="text-sm font-semibold">{t("auth.email")}</Label>
          <Input autoComplete="email" className="h-12 text-base" />
          <FieldError className="text-sm font-semibold" />
        </TextField>

        <PasswordField
          autoComplete="new-password"
          hint={t("auth.passwordHint", { min: MIN_PASSWORD_LENGTH })}
          label={t("auth.password")}
          name="password"
          validate={(value) => {
            if (value.length < MIN_PASSWORD_LENGTH)
              return t("auth.tooShort", { length: value.length, min: MIN_PASSWORD_LENGTH });
            if (value.length > MAX_PASSWORD_LENGTH) return t("auth.tooLong", { max: MAX_PASSWORD_LENGTH });
            return null;
          }}
        />

        <Button
          fullWidth
          className={`${primaryButton} w-full`}
          isPending={isPending}
          type="submit"
        >
          {t("auth.createMine")}
        </Button>
      </Form>

      <p className="text-center text-sm text-muted">
        {t("auth.alreadyRegistered")}{" "}
        <RouterLink className="font-semibold text-link underline underline-offset-4" to="/login">
          {t("auth.logIn")}
        </RouterLink>
      </p>
    </AuthLayout>
  );
}

export default Register;
