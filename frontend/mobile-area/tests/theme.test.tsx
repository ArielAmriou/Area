import { describe, expect, it, jest } from "@jest/globals";
import { render, screen, userEvent } from "@testing-library/react-native";
import * as ReactNative from "react-native";

import { ThemeToggle } from "@/components/ThemeToggle";
import { ThemeProvider } from "@/theme";

describe("theme switch", () => {
  it("starts from the system theme", async () => {
    jest.spyOn(ReactNative, "useColorScheme").mockReturnValue("dark");
    await render(<ThemeToggle />, { wrapper: ThemeProvider });

    expect(screen.getByRole("button", { name: "Switch to light theme" })).toBeOnTheScreen();
    jest.restoreAllMocks();
  });

  it("switches between light and dark", async () => {
    jest.spyOn(ReactNative, "useColorScheme").mockReturnValue("light");
    await render(<ThemeToggle />, { wrapper: ThemeProvider });
    const user = userEvent.setup();

    await user.press(screen.getByRole("button", { name: "Switch to dark theme" }));
    await user.press(screen.getByRole("button", { name: "Switch to light theme" }));

    expect(screen.getByRole("button", { name: "Switch to dark theme" })).toBeOnTheScreen();
    jest.restoreAllMocks();
  });
});
