import { beforeEach, describe, expect, it, jest } from "@jest/globals";
import { render, screen, userEvent, within } from "@testing-library/react-native";

import { getMe, logout } from "@/api/auth";
import { setApiUrl } from "@/api/client";
import Profile from "@/app/(tabs)/profile";
import i18n from "@/i18n";
import { formatDate } from "@/i18n/format";
import { initialsOf } from "@/utils/initials";

const mockReplace = jest.fn();

jest.mock("expo-router", () => ({ router: { replace: (href: string) => mockReplace(href) } }));
jest.mock("@/api/auth", () => ({ getMe: jest.fn(), logout: jest.fn() }));

const mockGetMe = jest.mocked(getMe);
const mockLogout = jest.mocked(logout);

const camille = {
  id: 1,
  email: "camille.martin@example.com",
  is_active: true,
  is_superuser: false,
  created_at: "2026-12-01T10:00:00",
};

beforeEach(() => {
  mockReplace.mockClear();
  mockGetMe.mockReset();
  mockLogout.mockReset().mockResolvedValue(undefined);
  setApiUrl("http://area.test");
});

describe("account screen", () => {
  it("shows the account details and the server", async () => {
    mockGetMe.mockResolvedValue(camille);
    await render(<Profile />);

    const card = within(await screen.findByTestId("profile-card"));
    expect(card.getByText("CM")).toBeOnTheScreen();
    expect(card.getByText("camille.martin@example.com")).toBeOnTheScreen();
    expect(card.getByText("December 1, 2026")).toBeOnTheScreen();
    expect(card.getByText("Member")).toBeOnTheScreen();
    expect(card.getByText("http://area.test")).toBeOnTheScreen();
  });

  it("goes back to the login screen when the token is no longer valid", async () => {
    mockGetMe.mockResolvedValue(null);
    await render(<Profile />);

    await screen.findByRole("button", { name: "Log out" });
    expect(mockLogout).toHaveBeenCalled();
    expect(mockReplace).toHaveBeenCalledWith("/login");
  });

  it("offers to try again when the server can't be reached", async () => {
    mockGetMe.mockRejectedValueOnce(new TypeError("Network request failed")).mockResolvedValue(camille);
    const user = userEvent.setup();
    await render(<Profile />);

    await user.press(await screen.findByRole("button", { name: "Try again" }));

    expect(await screen.findByText("camille.martin@example.com")).toBeOnTheScreen();
  });

  it("logs out", async () => {
    mockGetMe.mockResolvedValue(camille);
    const user = userEvent.setup();
    await render(<Profile />);

    await user.press(await screen.findByRole("button", { name: "Log out" }));

    expect(mockLogout).toHaveBeenCalled();
    expect(mockReplace).toHaveBeenCalledWith("/login");
  });
});

describe("helpers", () => {
  it.each([
    ["camille.martin@example.com", "CM"],
    ["jean-luc_picard@example.com", "JL"],
    ["root@example.com", "R"],
  ])("initials of %s are %s", (email, initials) => {
    expect(initialsOf(email)).toBe(initials);
  });

  it("formats a date in words", () => {
    expect(formatDate("2026-03-05T12:00:00", i18n.t)).toBe("March 5, 2026");
  });
});
