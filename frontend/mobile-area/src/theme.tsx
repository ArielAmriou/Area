import { createContext, use, useState, type ReactNode } from "react";
import { useColorScheme } from "react-native";

// Values from the AREA design system tokens (light and dark themes).
const light = {
  bg: "#f7f7f5",
  surface: "#ffffff",
  ink: "#16181d",
  inkMuted: "#4a4f59",
  line: "#d9dad6",
  border: "#8a8f98",
  primary: "#1747a6",
  danger: "#b42318",
  dangerSoft: "#fdecea",
  accent: "#ffc629",
  onAccent: "#16181d",
};

const dark: typeof light = {
  bg: "#111316",
  surface: "#1b1e23",
  ink: "#f2f3f5",
  inkMuted: "#b8bcc4",
  line: "#33373e",
  border: "#8a909b",
  primary: "#8fb4ff",
  danger: "#ff9b8f",
  dangerSoft: "#3d1714",
  accent: "#ffc629",
  onAccent: "#16181d",
};

export type Colors = typeof light;

export const space = { 1: 4, 2: 8, 3: 12, 4: 16, 6: 24, 8: 32, 12: 48 } as const;
export const radius = { sm: 6, md: 10, lg: 16 } as const;
export const targetMin = 48;

export type Scheme = "light" | "dark";

type ThemeContextValue = { scheme: Scheme; toggleScheme: () => void };

const ThemeContext = createContext<ThemeContextValue | null>(null);

/** Starts from the system theme; the person can then switch it by hand. */
export function ThemeProvider({ children }: { children: ReactNode }) {
  const system = useColorScheme();
  const [override, setOverride] = useState<Scheme | null>(null);
  const scheme: Scheme = override ?? (system === "dark" ? "dark" : "light");
  const toggleScheme = () => setOverride(scheme === "dark" ? "light" : "dark");

  return <ThemeContext value={{ scheme, toggleScheme }}>{children}</ThemeContext>;
}

export function useTheme(): ThemeContextValue {
  const value = use(ThemeContext);
  if (value === null) {
    throw new Error("useTheme must be used inside ThemeProvider");
  }
  return value;
}

export function useColors(): Colors {
  return useTheme().scheme === "dark" ? dark : light;
}
