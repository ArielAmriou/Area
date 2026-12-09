import type { SyntheticEvent } from "react";
import { Button, Checkbox, FieldError, Form, Input, Label, TextField } from "@heroui/react";
import { linkVariants } from "@heroui/styles";
import { Link as RouterLink } from "react-router";
import AuthTabs from "../Components/AuthTabs";
import GoogleIcon from "../Components/GoogleIcon";
import PasswordField from "../Components/PasswordField";

function Login() {
  const link = linkVariants();

  const onSubmit = (e: SyntheticEvent<HTMLFormElement>) => {
    e.preventDefault();
  };

  return (
    <main className="flex min-h-screen items-center justify-center p-4">
      <div className="flex w-full max-w-sm flex-col gap-6">
        <header className="flex flex-col gap-2 text-center">
          <h1 className="text-3xl font-semibold">Log in to your account</h1>
          <p className="text-muted">Welcome back! Please enter your details.</p>
        </header>

        <AuthTabs selected="login" />

        <Form className="flex flex-col gap-5" onSubmit={onSubmit}>
          <TextField isRequired fullWidth name="email" type="email">
            <Label>Email</Label>
            <Input autoComplete="email" placeholder="Enter your email" />
            <FieldError />
          </TextField>

          <PasswordField autoComplete="current-password" label="Password" name="password" />

          <div className="flex items-center justify-between">
            <Checkbox name="remember">
              <Checkbox.Content>
                <Checkbox.Control>
                  <Checkbox.Indicator />
                </Checkbox.Control>
                Remember for 30 days
              </Checkbox.Content>
            </Checkbox>
            <RouterLink className={`${link.base()} font-semibold text-accent no-underline`} to="/forgot-password">
              Forgot password
            </RouterLink>
          </div>

          <div className="flex flex-col gap-3">
            <Button fullWidth size="lg" type="submit">
              Sign in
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
              Sign in with Google
            </Button>
          </div>
        </Form>

        <p className="text-center text-sm text-muted">
          Don&apos;t have an account?{" "}
          <RouterLink className={`${link.base()} font-semibold text-accent no-underline`} to="/register">
            Sign up
          </RouterLink>
        </p>
      </div>
    </main>
  );
}

export default Login;
