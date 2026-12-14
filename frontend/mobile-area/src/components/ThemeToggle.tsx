import { Pressable, StyleSheet, Text } from "react-native";

import { radius, targetMin, useColors, useTheme } from "@/theme";

/** Switches between the light and dark themes. */
export function ThemeToggle() {
  const colors = useColors();
  const { scheme, toggleScheme } = useTheme();
  const dark = scheme === "dark";

  return (
    <Pressable
      accessibilityLabel={dark ? "Switch to light theme" : "Switch to dark theme"}
      accessibilityRole="button"
      hitSlop={4}
      onPress={toggleScheme}
      style={({ pressed }) => [
        styles.button,
        { borderColor: colors.ink, backgroundColor: colors.surface, opacity: pressed ? 0.8 : 1 },
      ]}
    >
      {/* U+263C and U+263E have no emoji form, so they take the text color. */}
      <Text style={[styles.glyph, { color: colors.ink }]}>{dark ? "☼" : "☾"}</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  button: {
    width: targetMin,
    height: targetMin,
    borderRadius: radius.md,
    borderWidth: 2,
    alignItems: "center",
    justifyContent: "center",
  },
  glyph: { fontSize: 22, lineHeight: 26 },
});
