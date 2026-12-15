import { router } from "expo-router";
import { useEffect, useState } from "react";
import { ActivityIndicator, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { getMe, logout, type User } from "@/api/auth";
import { Button } from "@/components/Button";
import { ThemeToggle } from "@/components/ThemeToggle";
import { space, useColors } from "@/theme";

/** Placeholder home screen: shows who is signed in, until the automations screen exists. */
export default function Home() {
  const colors = useColors();
  const [user, setUser] = useState<User | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    let active = true;
    getMe()
      .then(async (me) => {
        if (!active) return;
        if (me === null) {
          // No valid token anymore (expired or revoked): back to the login screen.
          await logout();
          router.replace("/login");
          return;
        }
        setUser(me);
      })
      .catch(() => active && setError(true));
    return () => {
      active = false;
    };
  }, []);

  const onLogout = async () => {
    await logout();
    router.replace("/login");
  };

  return (
    <SafeAreaView style={[styles.screen, { backgroundColor: colors.bg }]}>
      <View style={styles.appbar}>
        <ThemeToggle />
      </View>
      <View style={styles.content}>
        {user !== null ? (
          <Text style={[styles.body, { color: colors.ink }]}>Logged in as {user.email}</Text>
        ) : error ? (
          <Text style={[styles.body, { color: colors.danger }]}>Can&apos;t reach the server.</Text>
        ) : (
          <ActivityIndicator color={colors.ink} />
        )}
        <Button label="Log out" onPress={onLogout} testID="home-logout" variant="secondary" />
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1 },
  appbar: { flexDirection: "row", justifyContent: "flex-end", paddingHorizontal: space[4], minHeight: 56 },
  content: { flex: 1, justifyContent: "center", padding: space[4], gap: space[6] },
  body: { fontSize: 16, lineHeight: 24, textAlign: "center" },
});
