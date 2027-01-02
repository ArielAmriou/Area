import { useState, type SyntheticEvent } from "react";
import { Button, FieldError, Form, Input, Label, TextField } from "@heroui/react";
import { useTranslation } from "react-i18next";
import { Link as RouterLink, useNavigate } from "react-router";
import { login } from "../../api/auth";
import AuthLayout from "../../components/layout/AuthLayout";
import FormAlert from "../../components/form/FormAlert";
import GoogleIcon from "../../components/ui/GoogleIcon";
import OrDivider from "../../components/form/OrDivider";
import PasswordField from "../../components/form/PasswordField";
import { primaryButton, secondaryButton } from "../../components/ui/styles";

function Login() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);
  const [isPending, setPending] = useState(false);

  const onSubmit = async (e: SyntheticEvent<HTMLFormElement>) => {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    setError(null);
    setPending(true);
    try {
      const status = await login(String(form.get("email")), String(form.get("password")));
      if (status === 200) {
        navigate("/");
        return;
      }
      setError(status === 401 ? t("auth.wrongCredentials") : t("common.somethingWrong"));
    } catch {
      setError(t("common.cantReach"));
    } finally {
      setPending(false);
    }
  };

  return (
    <AuthLayout title={t("auth.loginTitle")}>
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

      <Form className="flex flex-col gap-6" onSubmit={onSubmit}>
        {error && <FormAlert message={error} />}

        <TextField isRequired fullWidth className="gap-2" name="email" type="email">
          <Label className="text-sm font-semibold">{t("auth.email")}</Label>
          <Input autoComplete="email" className="h-12 text-base" />
          <FieldError className="text-sm font-semibold" />
        </TextField>

        <PasswordField
          autoComplete="current-password"
          label={t("auth.password")}
          labelAside={
            <RouterLink className="text-sm text-link underline underline-offset-4" to="/forgot-password">
              {t("auth.forgot")}
            </RouterLink>
          }
          name="password"
        />

        <Button
          fullWidth
          className={`${primaryButton} w-full`}
          isPending={isPending}
          type="submit"
        >
          {t("auth.logIn")}
        </Button>
      </Form>

      <p className="text-center text-sm text-muted">
        {t("auth.noAccount")}{" "}
        <RouterLink className="font-semibold text-link underline underline-offset-4" to="/register">
          {t("auth.createAccount")}
        </RouterLink>
      </p>
    </AuthLayout>
  );
}

export default Login;
