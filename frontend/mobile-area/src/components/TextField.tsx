import { useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { Pressable, StyleSheet, Text, TextInput, View, type TextInputProps } from "react-native";

import { colors, radius, space, targetMin } from "@/theme";

type Props = Omit<TextInputProps, "style" | "secureTextEntry"> & {
  label: string;
  labelAside?: ReactNode;
  secret?: boolean;
};

export function TextField({ label, labelAside, secret = false, ...inputProps }: Props) {
  const { t } = useTranslation();
  const [shown, setShown] = useState(false);

  return (
    <View style={styles.field}>
      <View style={styles.labelRow}>
        <Text nativeID={`${label}-label`} style={[styles.label, { color: colors.ink }]}>
          {label}
        </Text>
        {labelAside}
      </View>
      <View style={[styles.box, { borderColor: colors.border, backgroundColor: colors.surface }]}>
        <TextInput
          {...inputProps}
          accessibilityLabelledBy={`${label}-label`}
          placeholderTextColor={colors.inkMuted}
          secureTextEntry={secret && !shown}
          style={[styles.input, { color: colors.ink }]}
        />
        {secret && (
          <Pressable
            accessibilityRole="button"
            accessibilityState={{ selected: shown }}
            onPress={() => setShown((value) => !value)}
            style={styles.toggle}
          >
            <Text style={[styles.toggleText, { color: colors.primary }]}>
              {shown ? t("field.hide") : t("field.show")}
            </Text>
          </Pressable>
        )}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  field: { gap: space[2] },
  labelRow: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", gap: space[2] },
  label: { fontSize: 14, lineHeight: 20, fontWeight: "600" },
  box: {
    minHeight: targetMin,
    flexDirection: "row",
    alignItems: "center",
    borderWidth: 2,
    borderRadius: radius.md,
  },
  input: { flex: 1, minHeight: targetMin, paddingHorizontal: space[4], fontSize: 16 },
  toggle: { minWidth: targetMin, minHeight: targetMin, paddingHorizontal: space[3], justifyContent: "center" },
  toggleText: { fontSize: 14, fontWeight: "600" },
});
