import { beforeEach, describe, expect, it, jest } from "@jest/globals";
import { render, screen, userEvent } from "@testing-library/react-native";

import { login } from "@/api/auth";
import { getApiUrl, setApiUrl } from "@/api/client";
import Login from "@/app/login";
import { ThemeProvider } from "@/theme";

const mockReplace = jest.fn();

jest.mock("expo-router", () => ({ router: { replace: (href: string) => mockReplace(href) } }));
jest.mock("@/api/auth", () => ({ login: jest.fn() }));

const mockLogin = jest.mocked(login);

async function renderLogin() {
  await render(<Login />, { wrapper: ThemeProvider });
  return userEvent.setup();
}

beforeEach(() => {
  mockReplace.mockClear();
  mockLogin.mockReset();
  setApiUrl("http://area.test");
});

describe("login screen", () => {
  it("asks for both fields before calling the server", async () => {
    const user = await renderLogin();

    await user.press(screen.getByRole("button", { name: "Log in" }));

    expect(await screen.findByText("Enter your email and password.")).toBeOnTheScreen();
    expect(mockLogin).not.toHaveBeenCalled();
  });

  it("logs in and opens the home screen", async () => {
    mockLogin.mockResolvedValue(200);
    const user = await renderLogin();

    await user.type(screen.getByLabelText("Email"), " camille@example.com ");
    await user.type(screen.getByLabelText("Password"), "secret");
    await user.press(screen.getByRole("button", { name: "Log in" }));

    expect(mockLogin).toHaveBeenCalledWith("camille@example.com", "secret");
    expect(mockReplace).toHaveBeenCalledWith("/home");
  });

  it.each([
    [401, "Incorrect email or password."],
    [500, "Something went wrong. Try again."],
  ])("shows the error for a %i answer", async (status, message) => {
    mockLogin.mockResolvedValue(status);
    const user = await renderLogin();

    await user.type(screen.getByLabelText("Email"), "camille@example.com");
    await user.type(screen.getByLabelText("Password"), "wrong");
    await user.press(screen.getByRole("button", { name: "Log in" }));

    expect(await screen.findByText(message)).toBeOnTheScreen();
    expect(mockReplace).not.toHaveBeenCalled();
  });

  it("says when the server can't be reached", async () => {
    mockLogin.mockRejectedValue(new TypeError("Network request failed"));
    const user = await renderLogin();

    await user.type(screen.getByLabelText("Email"), "camille@example.com");
    await user.type(screen.getByLabelText("Password"), "secret");
    await user.press(screen.getByRole("button", { name: "Log in" }));

    expect(await screen.findByText("Can't reach the server. Check its address and try again.")).toBeOnTheScreen();
  });

  it("changes the server the app calls", async () => {
    const user = await renderLogin();

    await user.press(screen.getByRole("button", { name: "Edit" }));
    const server = screen.getByLabelText("Server");
    await user.clear(server);
    await user.type(server, "http://192.168.1.20:8000/");
    await user.press(screen.getByRole("button", { name: "Done" }));

    expect(screen.getByText("http://192.168.1.20:8000/")).toBeOnTheScreen();
    expect(getApiUrl()).toBe("http://192.168.1.20:8000");
  });

  it("shows and hides the password", async () => {
    const user = await renderLogin();
    const password = screen.getByLabelText("Password");

    expect(password).toHaveProp("secureTextEntry", true);
    await user.press(screen.getByRole("button", { name: "Show" }));
    expect(password).toHaveProp("secureTextEntry", false);
    await user.press(screen.getByRole("button", { name: "Hide" }));
    expect(password).toHaveProp("secureTextEntry", true);
  });
});
