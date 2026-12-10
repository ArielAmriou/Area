import { useState, type SyntheticEvent } from "react";
import { Button, FieldError, Form, Input, Label, TextField } from "@heroui/react";
import { Link as RouterLink, useNavigate } from "react-router";
import { login, register } from "../auth";
import AuthLayout from "../Components/AuthLayout";
import FormAlert from "../Components/FormAlert";
import GoogleIcon from "../Components/GoogleIcon";
import OrDivider from "../Components/OrDivider";
import PasswordField from "../Components/PasswordField";

// Same limits as the server's UserCreate schema, checked here only to answer faster.
const MIN_PASSWORD_LENGTH = 8;
const MAX_PASSWORD_LENGTH = 128;

function Register() {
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
      if (status === 409) setFieldErrors({ email: "This email is already registered." });
      else if (status === 422) setError("Check the email and password, then try again.");
      else setError("Something went wrong. Try again.");
    } catch {
      setError("Can't reach the server. Try again.");
    } finally {
      setPending(false);
    }
  };

  return (
    <AuthLayout title="Create an account">
      <Button
        fullWidth
        className="h-12 rounded-[10px] border-2 border-edge text-sm font-semibold"
        variant="outline"
        onPress={() => {
          // TODO: start the Google OAuth flow once the server exposes it.
        }}
      >
        <GoogleIcon />
        Continue with Google
      </Button>

      <OrDivider />

      <Form className="flex flex-col gap-6" validationErrors={fieldErrors} onSubmit={onSubmit}>
        {error && <FormAlert message={error} />}

        <TextField isRequired fullWidth className="gap-2" name="email" type="email">
          <Label className="text-sm font-semibold">Email</Label>
          <Input autoComplete="email" className="h-12 text-base" />
          <FieldError className="text-sm font-semibold" />
        </TextField>

        <PasswordField
          autoComplete="new-password"
          hint={`At least ${MIN_PASSWORD_LENGTH} characters`}
          label="Password"
          name="password"
          validate={(value) => {
            if (value.length < MIN_PASSWORD_LENGTH)
              return `Too short: ${value.length} characters out of ${MIN_PASSWORD_LENGTH}.`;
            if (value.length > MAX_PASSWORD_LENGTH) return `At most ${MAX_PASSWORD_LENGTH} characters.`;
            return null;
          }}
        />

        <Button
          fullWidth
          className="h-12 rounded-[10px] border-2 border-edge bg-brand text-sm font-semibold text-brand-foreground shadow-edge-sm hover:brightness-94"
          isPending={isPending}
          type="submit"
        >
          Create my account
        </Button>
      </Form>

      <p className="text-center text-sm text-muted">
        Already registered?{" "}
        <RouterLink className="font-semibold text-link underline underline-offset-4" to="/login">
          Log in
        </RouterLink>
      </p>
    </AuthLayout>
  );
}

export default Register;
