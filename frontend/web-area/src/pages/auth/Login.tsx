import { useState, type SyntheticEvent } from "react";
import { Button, FieldError, Form, Input, Label, TextField } from "@heroui/react";
import { Link as RouterLink, useNavigate, useSearchParams } from "react-router";
import { login } from "../../api/auth";
import { API_URL } from "../../api/client";
import AuthLayout from "../../components/layout/AuthLayout";
import FormAlert from "../../components/form/FormAlert";
import GoogleIcon from "../../components/ui/GoogleIcon";
import OrDivider from "../../components/form/OrDivider";
import PasswordField from "../../components/form/PasswordField";
import { primaryButton, secondaryButton } from "../../components/ui/styles";

// Error codes the server appends as ?error=<code> when a Google sign-in fails
// (see /auth/google/callback). Anything unexpected falls back to a generic message.
const GOOGLE_ERRORS: Record<string, string> = {
  google_cancelled: "Google sign-in was cancelled.",
  google_failed: "Google sign-in failed. Try again.",
  google_unavailable: "Google sign-in is unavailable right now.",
  email_not_verified: "Your Google email isn't verified, so we can't sign you in with it.",
  account_disabled: "This account is disabled.",
};

function Login() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const googleErrorCode = searchParams.get("error");
  const [error, setError] = useState<string | null>(
    googleErrorCode ? (GOOGLE_ERRORS[googleErrorCode] ?? GOOGLE_ERRORS.google_failed) : null,
  );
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
      setError(status === 401 ? "Incorrect email or password." : "Something went wrong. Try again.");
    } catch {
      setError("Can't reach the server. Try again.");
    } finally {
      setPending(false);
    }
  };

  return (
    <AuthLayout title="Log in">
      <Button
        fullWidth
        className={secondaryButton}
        variant="outline"
        onPress={() => {
          // Full-page navigation: the server redirects to Google, then back to
          // the web client. It is not a fetch call (see /auth/google/login).
          window.location.href = `${API_URL}/auth/google/login`;
        }}
      >
        <GoogleIcon />
        Continue with Google
      </Button>

      <OrDivider />

      <Form className="flex flex-col gap-6" onSubmit={onSubmit}>
        {error && <FormAlert message={error} />}

        <TextField isRequired fullWidth className="gap-2" name="email" type="email">
          <Label className="text-sm font-semibold">Email</Label>
          <Input autoComplete="email" className="h-12 text-base" />
          <FieldError className="text-sm font-semibold" />
        </TextField>

        <PasswordField
          autoComplete="current-password"
          label="Password"
          labelAside={
            <RouterLink className="text-sm text-link underline underline-offset-4" to="/forgot-password">
              Forgot?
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
          Log in
        </Button>
      </Form>

      <p className="text-center text-sm text-muted">
        No account?{" "}
        <RouterLink className="font-semibold text-link underline underline-offset-4" to="/register">
          Create an account
        </RouterLink>
      </p>
    </AuthLayout>
  );
}

export default Login;
