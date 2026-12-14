import type { BottomTabBarProps } from "expo-router/js-tabs";
import { Pressable, StyleSheet, Text, View } from "react-native";

import { colors } from "@/theme";

/**
 * Bottom tab bar of the design: surface background, 64px tabs with their icon, and a 3px blue bar
 * on top of the current tab, which also shows its label.
 * Same press handling as the default tab bar of Expo Router.
 */
export function TabBar({ state, descriptors, emitter, navigateToTab, insets }: BottomTabBarProps) {
  return (
    <View role="tablist" style={[styles.bar, { paddingBottom: insets.bottom }]}>
      {state.routes.map((route, index) => {
        const { options } = descriptors[route.key];
        const focused = state.index === index;
        const label = options.title ?? route.name;
        const color = focused ? colors.primary : colors.inkMuted;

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
            {focused && <View style={styles.indicator} />}
            {options.tabBarIcon?.({ focused, color, size: 24 })}
            {/* As in the design: the label only shows under the current tab (aria-label names the others). */}
            {focused && <Text style={[styles.label, { color }]}>{label}</Text>}
          </Pressable>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  bar: {
    flexDirection: "row",
    backgroundColor: colors.surface,
    borderTopWidth: 1,
    borderTopColor: colors.line,
  },
  tab: { flex: 1, minHeight: 64, alignItems: "center", justifyContent: "center", gap: 2 },
  indicator: { position: "absolute", top: 0, left: 0, right: 0, height: 3, backgroundColor: colors.primary },
  label: { fontSize: 14, lineHeight: 20, fontWeight: "600" },
});
