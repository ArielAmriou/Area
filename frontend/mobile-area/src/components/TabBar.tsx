import type { BottomTabBarProps } from "expo-router/js-tabs";
import { Pressable, StyleSheet, Text, View } from "react-native";

import { colors, radius, space, targetMin } from "@/theme";

/**
 * Bottom tab bar in the "Signal" identity of the design, like the web top bar: a black bar with
 * gray icons, and the current tab on a yellow block with its icon and label.
 * Same press handling as the default tab bar of Expo Router.
 */
export function TabBar({ state, descriptors, emitter, navigateToTab, insets }: BottomTabBarProps) {
  return (
    <View role="tablist" style={[styles.bar, { paddingBottom: space[2] + insets.bottom }]}>
      {state.routes.map((route, index) => {
        const { options } = descriptors[route.key];
        const focused = state.index === index;
        const label = options.title ?? route.name;
        const color = focused ? colors.onAccent : colors.barMuted;

        const onPress = () => {
          const event = emitter.emit({ type: "tabPress", target: route.key, canPreventDefault: true });
          if (!focused && !event.defaultPrevented) {
            navigateToTab(route.key);
          }
        };

        return (
          <Pressable
            aria-label={label}
            aria-selected={focused}
            key={route.key}
            onPress={onPress}
            role="tab"
            style={styles.tab}
            testID={options.tabBarButtonTestID}
          >
            <View style={[styles.item, focused && styles.itemCurrent]}>
              {options.tabBarIcon?.({ focused, color, size: 24 })}
              {/* As in the design: only the current tab shows its label (aria-label names the others). */}
              {focused && <Text style={[styles.label, { color }]}>{label}</Text>}
            </View>
          </Pressable>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  bar: {
    flexDirection: "row",
    gap: space[2],
    paddingTop: space[2],
    paddingHorizontal: space[2],
    backgroundColor: colors.bar,
    borderTopWidth: 1,
    borderTopColor: colors.barLine,
  },
  tab: { flex: 1, alignItems: "center", justifyContent: "center" },
  item: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: space[2],
    minHeight: targetMin,
    minWidth: targetMin,
    paddingHorizontal: space[4],
    borderRadius: radius.md,
  },
  itemCurrent: { backgroundColor: colors.accent },
  label: { fontSize: 14, lineHeight: 20, fontWeight: "600" },
});
