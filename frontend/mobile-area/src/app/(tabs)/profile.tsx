import { router } from "expo-router";
import { useCallback, useEffect, useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { ActivityIndicator, ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { getMe, logout, type User } from "@/api/auth";
import { getApiUrl } from "@/api/client";
import { Button } from "@/components/Button";
import { ScreenTitle } from "@/components/ScreenTitle";
import { formatDate } from "@/i18n/format";
import { colors, radius, space } from "@/theme";
import { initialsOf } from "@/utils/initials";

type LoadResult = User | null | "unreachable";

async function fetchMe(): Promise<LoadResult> {
  try {
    return await getMe();
  } catch {
    return "unreachable";
  }
}

/** The signed-in account: its details, the server the app uses, and logging out. */
export default function Profile() {
  const { t } = useTranslation();
  const [user, setUser] = useState<User | null>(null);
  const [loadError, setLoadError] = useState(false);

  const onLogout = useCallback(async () => {
    await logout();
    router.replace("/login");
  }, []);

  const apply = useCallback(
    (result: LoadResult) => {
      if (result === "unreachable") {
        setLoadError(true);
      } else if (result === null) {
        // The token expired or was revoked.
        onLogout();
      } else {
        setUser(result);
        setLoadError(false);
      }
    },
    [onLogout],
  );

  useEffect(() => {
    fetchMe().then(apply);
  }, [apply]);

  const retry = async () => apply(await fetchMe());

  return (
    <SafeAreaView edges={["top", "left", "right"]} style={styles.screen}>
      <ScreenTitle>{t("profile.title")}</ScreenTitle>
      <ScrollView contentContainerStyle={styles.content}>
        {user !== null ? (
          <View style={styles.card} testID="profile-card">
            <View style={styles.identity}>
              <View style={styles.avatar}>
                <Text style={styles.avatarText}>{initialsOf(user.email)}</Text>
              </View>
              <Text numberOfLines={1} style={styles.email}>
                {user.email}
              </Text>
            </View>
            <View>
              <Detail label={t("profile.memberSince")}>{formatDate(user.created_at, t)}</Detail>
              <Detail label={t("profile.role")}>{user.is_superuser ? t("profile.admin") : t("profile.member")}</Detail>
              <Detail label={t("profile.server")}>{getApiUrl()}</Detail>
            </View>
          </View>
        ) : loadError ? (
          <View style={styles.center}>
            <Text style={[styles.body, styles.centerText]}>{t("profile.loadError")}</Text>
            <Button label={t("common.tryAgain")} onPress={retry} variant="secondary" />
          </View>
        ) : (
          <ActivityIndicator accessibilityLabel={t("common.loading")} color={colors.ink} style={styles.center} />
        )}

        <Button label={t("profile.logOut")} onPress={onLogout} testID="profile-logout" variant="secondary" />
      </ScrollView>
    </SafeAreaView>
  );
}

/** One line of the account details: a label, then its value. */
function Detail({ label, children }: { label: string; children: ReactNode }) {
  return (
    <View style={styles.detail}>
      <Text style={styles.detailLabel}>{label}</Text>
      <Text style={styles.detailValue}>{children}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.bg },
  content: { padding: space[4], gap: space[6] },
  center: { gap: space[4], paddingVertical: space[6] },
  card: {
    gap: space[4],
    padding: space[4],
    borderWidth: 2,
    borderRadius: radius.lg,
    borderColor: colors.ink,
    backgroundColor: colors.surface,
    boxShadow: `5px 5px 0 ${colors.ink}`,
  },
  identity: { flexDirection: "row", alignItems: "center", gap: space[4] },
  avatar: {
    width: 56,
    height: 56,
    borderRadius: 999,
    borderWidth: 2,
    borderColor: colors.ink,
    backgroundColor: colors.accent,
    alignItems: "center",
    justifyContent: "center",
  },
  avatarText: { fontSize: 17, fontWeight: "700", color: colors.onAccent },
  email: { flex: 1, fontSize: 17, lineHeight: 24, fontWeight: "600", color: colors.ink },
  detail: {
    flexDirection: "row",
    flexWrap: "wrap",
    justifyContent: "space-between",
    gap: space[2],
    paddingVertical: space[3],
    borderTopWidth: 1,
    borderTopColor: colors.line,
  },
  detailLabel: { fontSize: 14, lineHeight: 20, color: colors.inkMuted },
  detailValue: { fontSize: 14, lineHeight: 20, fontWeight: "600", color: colors.ink, flexShrink: 1 },
  body: { fontSize: 16, lineHeight: 24, color: colors.ink },
  centerText: { textAlign: "center" },
});
