import { StyleSheet, Text, View } from "react-native";

import { colors, space } from "@/theme";

/** The screen title (one per screen), on the yellow highlighter band of the design. */
export function ScreenTitle({ children }: { children: string }) {
  return (
    <View style={styles.bar}>
      <View style={styles.wrap}>
        <Text accessibilityRole="header" style={styles.title}>
          {children}
        </Text>
        <View style={styles.band} />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  bar: { paddingHorizontal: space[4], paddingTop: space[4], paddingBottom: space[2] },
  wrap: { alignSelf: "flex-start" },
  title: { fontSize: 32, lineHeight: 38, fontWeight: "700", letterSpacing: -1, zIndex: 1, color: colors.ink },
  band: {
    position: "absolute",
    left: -4,
    right: -4,
    bottom: 4,
    height: 14,
    borderRadius: 2,
    backgroundColor: colors.accent,
  },
});
