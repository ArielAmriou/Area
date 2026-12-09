import type { SyntheticEvent } from "react";
import { Button, FieldError, Form, Input, Label, TextField } from "@heroui/react";
import { Link as RouterLink } from "react-router";
import AuthLayout from "../Components/AuthLayout";
import GoogleIcon from "../Components/GoogleIcon";
import OrDivider from "../Components/OrDivider";
import PasswordField from "../Components/PasswordField";

const MIN_PASSWORD_LENGTH = 8;

function Register() {
  const onSubmit = (e: SyntheticEvent<HTMLFormElement>) => {
    e.preventDefault();
    // TODO: call the register endpoint through the generated OpenAPI client once it exists.
  };

  return (
    <AuthLayout title="Create an account">
      <Button
        fullWidth
        className="h-12 rounded-[10px] border-field-border text-sm font-semibold"
        variant="outline"
        onPress={() => {
          // TODO: start the Google OAuth flow once the server exposes it.
        }}
      >
        <GoogleIcon />
        Continue with Google
      </Button>

      <OrDivider />

      <Form className="flex flex-col gap-6" onSubmit={onSubmit}>
        <TextField fullWidth className="gap-2" maxLength={50} name="username">
          <Label className="text-sm font-semibold">Username</Label>
          <Input autoComplete="nickname" className="h-12 text-base" />
          <FieldError className="text-sm font-semibold" />
        </TextField>

        <TextField isRequired fullWidth className="gap-2" name="email" type="email">
          <Label className="text-sm font-semibold">Email</Label>
          <Input autoComplete="email" className="h-12 text-base" />
          <FieldError className="text-sm font-semibold" />
        </TextField>

        <PasswordField
          autoComplete="new-password"
          label="Password"
          hint={`At least ${MIN_PASSWORD_LENGTH} characters`}
          name="password"
          validate={(value) =>
            value.length < MIN_PASSWORD_LENGTH
              ? `Too short: ${value.length} characters out of ${MIN_PASSWORD_LENGTH}.`
              : null
          }
        />

        <Button fullWidth className="h-12 rounded-[10px] text-sm font-semibold" type="submit">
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
