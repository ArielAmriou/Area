import type { ReactNode } from "react";
import { Pressable, StyleSheet, Text } from "react-native";

import { radius, space, targetMin, useColors } from "@/theme";

type Props = {
  label: string;
  onPress: () => void;
  variant?: "primary" | "secondary";
  icon?: ReactNode;
  testID?: string;
};

export function Button({ label, onPress, variant = "primary", icon, testID }: Props) {
  const colors = useColors();
  const primary = variant === "primary";

  return (
    <Pressable
      accessibilityRole="button"
      onPress={onPress}
      testID={testID}
      style={({ pressed }) => [
        styles.button,
        {
          backgroundColor: primary ? colors.accent : colors.surface,
          borderColor: colors.ink,
          opacity: pressed ? 0.8 : 1,
        },
        primary && { boxShadow: `3px 3px 0 ${colors.ink}` },
      ]}
    >
      {icon}
      <Text style={[styles.label, { color: primary ? colors.onAccent : colors.ink }]}>{label}</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  button: {
    minHeight: targetMin,
    paddingHorizontal: space[6],
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: space[2],
    borderRadius: radius.md,
    borderWidth: 2,
  },
  label: { fontSize: 16, lineHeight: 24, fontWeight: "600" },
});
