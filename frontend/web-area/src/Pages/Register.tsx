import { useState, type SyntheticEvent } from "react";
import { Button, Description, FieldError, Form, Input, Label, TextField } from "@heroui/react";
import { linkVariants } from "@heroui/styles";
import { Link as RouterLink } from "react-router";
import AuthTabs from "../Components/AuthTabs";
import GoogleIcon from "../Components/GoogleIcon";
import PasswordField from "../Components/PasswordField";

function Register() {
  const link = linkVariants();
  const [password, setPassword] = useState("");

  const onSubmit = (e: SyntheticEvent<HTMLFormElement>) => {
    e.preventDefault();
    // TODO: call the register endpoint through the generated OpenAPI client once it exists.
  };

  return (
    <main className="flex min-h-screen items-center justify-center p-4">
      <div className="flex w-full max-w-sm flex-col gap-6">
        <header className="flex flex-col gap-2 text-center">
          <h1 className="text-3xl font-semibold">Create an account</h1>
          <p className="text-muted">Connect your services and automate everything.</p>
        </header>

        <AuthTabs selected="signup" />

        <Form className="flex flex-col gap-5" onSubmit={onSubmit}>
          <TextField fullWidth maxLength={50} name="username">
            <Label>Username</Label>
            <Input autoComplete="nickname" placeholder="Enter your username" />
            <FieldError />
          </TextField>

          <TextField isRequired fullWidth name="email" type="email">
            <Label>Email</Label>
            <Input autoComplete="email" placeholder="Enter your email" />
            <FieldError />
          </TextField>

          <PasswordField
            autoComplete="new-password"
            description={<Description>Must be at least 8 characters.</Description>}
            label="Password"
            name="password"
            validate={(value) => (value.length < 8 ? "Password must be at least 8 characters" : null)}
            onChange={setPassword}
          />

          <PasswordField
            autoComplete="new-password"
            label="Confirm password"
            name="confirmPassword"
            validate={(value) => (value !== password ? "Passwords do not match" : null)}
          />

          <div className="flex flex-col gap-3">
            <Button fullWidth size="lg" type="submit">
              Get started
            </Button>
            <Button
              fullWidth
              size="lg"
              variant="outline"
              onPress={() => {
                // TODO: start the Google OAuth flow once the server exposes it.
              }}
            >
              <GoogleIcon />
              Sign up with Google
            </Button>
          </div>
        </Form>

        <p className="text-center text-sm text-muted">
          Already have an account?{" "}
          <RouterLink className={`${link.base()} font-semibold text-accent no-underline`} to="/login">
            Log in
          </RouterLink>
        </p>
      </div>
    </main>
  );
}

export default Register;
