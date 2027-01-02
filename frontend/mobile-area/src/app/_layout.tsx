import { Stack } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { useDeviceLanguage } from "@/i18n/useLanguage";

export default function RootLayout() {
  useDeviceLanguage();
  return (
    <>
      <StatusBar style="dark" />
      <Stack>
        <Stack.Screen name="login" options={{ headerShown: false }} />
        <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
      </Stack>
    </>
  );
}
