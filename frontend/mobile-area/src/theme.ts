// Values from the AREA design system tokens (light theme: the app has no dark mode).
export const colors = {
  bg: "#f7f7f5",
  surface: "#ffffff",
  surfaceSunken: "#eeeeea",
  ink: "#16181d",
  inkMuted: "#4a4f59",
  line: "#d9dad6",
  border: "#8a8f98",
  primary: "#1747a6",
  primarySoft: "#e6eefc",
  success: "#005f73",
  danger: "#b42318",
  dangerSoft: "#fdecea",
  accent: "#ffc629",
  onAccent: "#16181d",
  // Black navigation bar of the "Signal" identity (same as the web top bar).
  bar: "#16181d",
  barLine: "#33373e",
  barMuted: "#b8bcc4",
};


export const space = { 1: 4, 2: 8, 3: 12, 4: 16, 6: 24, 8: 32, 12: 48 } as const;
export const radius = { sm: 6, md: 10, lg: 16 } as const;
export const targetMin = 48;
