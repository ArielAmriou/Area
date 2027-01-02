import { router } from "expo-router";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { ActivityIndicator, KeyboardAvoidingView, Platform, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { login } from "@/api/auth";
import { getApiUrl, setApiUrl } from "@/api/client";
import { Button } from "@/components/Button";
import { TextField } from "@/components/TextField";
import { colors, radius, space, targetMin } from "@/theme";

export default function Login() {
  const { t } = useTranslation();
  const [server, setServer] = useState(getApiUrl);
  const [editingServer, setEditingServer] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  const onServerChange = (value: string) => {
    setServer(value);
    setApiUrl(value);
  };

  // The server has no Google sign-in for mobile yet.
  const onGoogle = () => {};

  const onSubmit = async () => {
    if (pending) return;
    if (email.trim() === "" || password === "") {
      setError(t("login.enterBoth"));
      return;
    }
    setError(null);
    setPending(true);
    try {
      const status = await login(email.trim(), password);
      if (status === 200) {
        router.replace("/workflows");
        return;
      }
      setError(status === 401 ? t("login.wrongCredentials") : t("common.somethingWrong"));
    } catch {
      setError(t("login.cantReach"));
    } finally {
      setPending(false);
    }
  };

  return (
    <SafeAreaView style={[styles.screen, { backgroundColor: colors.bg }]}>
      <View style={styles.appbar}>
        <View style={[styles.logoMark, { backgroundColor: colors.accent }]}>
          <Text style={[styles.logoLetter, { color: colors.onAccent }]}>A</Text>
        </View>
        <Text style={[styles.logoText, { color: colors.ink }]}>area</Text>
      </View>

      <KeyboardAvoidingView behavior={Platform.OS === "ios" ? "padding" : undefined} style={styles.flex}>
        <ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
          <View style={styles.titleWrap}>
            <Text accessibilityRole="header" style={[styles.title, { color: colors.ink }]}>
              {t("login.title")}
            </Text>
            <View style={[styles.titleBand, { backgroundColor: colors.accent }]} />
          </View>

          <View style={[styles.card, { backgroundColor: colors.surface, borderColor: colors.ink }]}>
            <View style={styles.flex}>
              <Text style={[styles.small, { color: colors.inkMuted }]}>{t("login.server")}</Text>
              {editingServer ? (
                <TextInput
                  accessibilityLabel={t("login.server")}
                  autoCapitalize="none"
                  autoCorrect={false}
                  autoFocus
                  inputMode="url"
                  onChangeText={onServerChange}
                  onSubmitEditing={() => setEditingServer(false)}
                  style={[styles.data, styles.serverInput, { color: colors.ink, borderColor: colors.border }]}
                  value={server}
                />
              ) : (
                <Text numberOfLines={1} style={[styles.data, { color: colors.ink }]}>
                  {server}
                </Text>
              )}
            </View>
            <Pressable
              accessibilityRole="button"
              onPress={() => setEditingServer((value) => !value)}
              style={styles.linkButton}
            >
              <Text style={[styles.strong, { color: colors.primary }]}>{editingServer ? t("login.done") : t("login.edit")}</Text>
            </Pressable>
          </View>

          <Button
            icon={
              <View style={[styles.googleTile, { borderColor: colors.ink }]}>
                <Text style={[styles.strong, { color: colors.ink }]}>G</Text>
              </View>
            }
            label={t("login.google")}
            onPress={onGoogle}
            variant="secondary"
          />

          <View accessibilityElementsHidden importantForAccessibility="no-hide-descendants" style={styles.divider}>
            <View style={[styles.dividerLine, { backgroundColor: colors.line }]} />
            <Text style={[styles.small, { color: colors.inkMuted }]}>{t("login.or")}</Text>
            <View style={[styles.dividerLine, { backgroundColor: colors.line }]} />
          </View>

          {error !== null && (
            <View
              accessibilityLiveRegion="polite"
              accessibilityRole="alert"
              style={[styles.alert, { borderColor: colors.danger, backgroundColor: colors.dangerSoft }]}
            >
              <Text style={[styles.strong, { color: colors.ink }]}>{error}</Text>
            </View>
          )}

          <TextField
            autoCapitalize="none"
            autoComplete="email"
            inputMode="email"
            label={t("login.email")}
            onChangeText={setEmail}
            testID="login-email"
            textContentType="emailAddress"
            value={email}
          />
          <TextField
            autoComplete="current-password"
            label={t("login.password")}
            labelAside={
              <Pressable accessibilityRole="link" onPress={() => {}}>
                <Text style={[styles.small, styles.underline, { color: colors.primary }]}>{t("login.forgot")}</Text>
              </Pressable>
            }
            onChangeText={setPassword}
            onSubmitEditing={onSubmit}
            secret
            testID="login-password"
            textContentType="password"
            value={password}
          />
        </ScrollView>

        <View style={[styles.footer, { borderColor: colors.line, backgroundColor: colors.bg }]}>
          <Button
            icon={pending ? <ActivityIndicator color={colors.onAccent} /> : undefined}
            label={pending ? t("login.loggingIn") : t("login.logIn")}
            onPress={onSubmit}
            testID="login-submit"
          />
          <Text style={[styles.small, styles.center, { color: colors.inkMuted }]}>
            {t("login.noAccount")}{" "}
            <Text accessibilityRole="link" onPress={() => {}} style={[styles.strong, styles.underline, { color: colors.primary }]}>
              {t("login.createAccount")}
            </Text>
          </Text>
        </View>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1 },
  flex: { flex: 1 },
  appbar: {
    flexDirection: "row",
    alignItems: "center",
    gap: space[2],
    paddingHorizontal: space[4],
    minHeight: 56,
  },
  logoMark: { width: 32, height: 32, borderRadius: radius.sm, alignItems: "center", justifyContent: "center" },
  logoLetter: { fontSize: 16, fontWeight: "700" },
  logoText: { fontSize: 18, fontWeight: "700" },
  content: { padding: space[4], gap: space[6] },
  titleWrap: { alignSelf: "flex-start", marginTop: space[4] },
  title: { fontSize: 32, lineHeight: 38, fontWeight: "700", letterSpacing: -1, zIndex: 1 },
  titleBand: { position: "absolute", left: -4, right: -4, bottom: 4, height: 14, borderRadius: 2 },
  card: {
    flexDirection: "row",
    alignItems: "center",
    gap: space[3],
    paddingVertical: space[3],
    paddingLeft: space[4],
    borderWidth: 2,
    borderRadius: radius.lg,
  },
  serverInput: { borderBottomWidth: 2, paddingVertical: space[1] },
  linkButton: { minWidth: targetMin, minHeight: targetMin, paddingHorizontal: space[4], justifyContent: "center" },
  googleTile: {
    width: 28,
    height: 28,
    borderRadius: radius.sm,
    borderWidth: 2,
    alignItems: "center",
    justifyContent: "center",
  },
  alert: { borderWidth: 2, borderRadius: radius.md, padding: space[4] },
  divider: { flexDirection: "row", alignItems: "center", gap: space[3] },
  dividerLine: { flex: 1, height: 1 },
  footer: { padding: space[4], gap: space[3], borderTopWidth: 1 },
  small: { fontSize: 14, lineHeight: 20 },
  strong: { fontSize: 14, lineHeight: 20, fontWeight: "600" },
  data: { fontSize: 15, lineHeight: 22, fontFamily: Platform.select({ ios: "Menlo", default: "monospace" }) },
  underline: { textDecorationLine: "underline" },
  center: { textAlign: "center" },
});
