import { Pressable, StyleSheet, View } from "react-native";

import { colors, space, targetMin } from "@/theme";

type Props = {
  /** What the switch turns on, read by screen readers. */
  label: string;
  value: boolean;
  onValueChange: (value: boolean) => void;
  disabled?: boolean;
  testID?: string;
};

/** On / off switch from the design: ink track with a yellow thumb when on. */
export function Switch({ label, value, onValueChange, disabled = false, testID }: Props) {

  return (
    <Pressable
      // role / aria-* (not accessibilityState): React Native Web only maps these to the DOM.
      aria-checked={value}
      aria-disabled={disabled}
      aria-label={label}
      disabled={disabled}
      onPress={() => onValueChange(!value)}
      role="switch"
      style={[styles.target, disabled && styles.disabled]}
      testID={testID}
    >
      <View
        style={[
          styles.track,
          value
            ? { backgroundColor: colors.ink, borderColor: colors.ink }
            : { backgroundColor: colors.surfaceSunken, borderColor: colors.border },
        ]}
      >
        <View
          style={[
            styles.thumb,
            value ? { left: 24, backgroundColor: colors.accent } : { left: 4, backgroundColor: colors.inkMuted },
          ]}
        />
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  target: { minWidth: targetMin, minHeight: targetMin, alignItems: "center", justifyContent: "center", paddingLeft: space[2] },
  disabled: { opacity: 0.5 },
  track: { width: 52, height: 32, borderRadius: 999, borderWidth: 2 },
  thumb: { position: "absolute", top: 4, width: 20, height: 20, borderRadius: 999 },
});
