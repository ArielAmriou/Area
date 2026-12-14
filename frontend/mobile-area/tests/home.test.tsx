import { beforeEach, describe, expect, it, jest } from "@jest/globals";
import { render, screen, userEvent } from "@testing-library/react-native";

import { getMe, logout } from "@/api/auth";
import Home from "@/app/home";
import { ThemeProvider } from "@/theme";

const mockReplace = jest.fn();

jest.mock("expo-router", () => ({ router: { replace: (href: string) => mockReplace(href) } }));
jest.mock("@/api/auth", () => ({ getMe: jest.fn(), logout: jest.fn() }));

const mockGetMe = jest.mocked(getMe);
const mockLogout = jest.mocked(logout);

const camille = { id: 1, email: "camille@example.com", is_active: true, is_superuser: false, created_at: "2026-12-01T10:00:00Z" };

beforeEach(() => {
  mockReplace.mockClear();
  mockGetMe.mockReset();
  mockLogout.mockReset().mockResolvedValue(undefined);
});

describe("home screen", () => {
  it("shows the signed-in user", async () => {
    mockGetMe.mockResolvedValue(camille);
    await render(<Home />, { wrapper: ThemeProvider });

    expect(await screen.findByText("Logged in as camille@example.com")).toBeOnTheScreen();
  });

  it("goes back to the login screen when the token is no longer valid", async () => {
    mockGetMe.mockResolvedValue(null);
    await render(<Home />, { wrapper: ThemeProvider });

    await screen.findByRole("button", { name: "Log out" });
    expect(mockLogout).toHaveBeenCalled();
    expect(mockReplace).toHaveBeenCalledWith("/login");
  });

  it("says when the server can't be reached", async () => {
    mockGetMe.mockRejectedValue(new TypeError("Network request failed"));
    await render(<Home />, { wrapper: ThemeProvider });

    expect(await screen.findByText("Can't reach the server.")).toBeOnTheScreen();
  });

  it("logs out", async () => {
    mockGetMe.mockResolvedValue(camille);
    await render(<Home />, { wrapper: ThemeProvider });
    const user = userEvent.setup();

    await user.press(await screen.findByRole("button", { name: "Log out" }));

    expect(mockLogout).toHaveBeenCalled();
    expect(mockReplace).toHaveBeenCalledWith("/login");
  });
});
