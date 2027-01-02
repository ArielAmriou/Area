import { Tabs } from "expo-router/js-tabs";
import { useTranslation } from "react-i18next";

import { Icon } from "@/components/Icon";
import { TabBar } from "@/components/TabBar";

/** Signed-in screens, with the tab bar of the design at the bottom. */
export default function TabsLayout() {
  const { t } = useTranslation();
  return (
    <Tabs screenOptions={{ headerShown: false }} tabBar={(props) => <TabBar {...props} />}>
      <Tabs.Screen
        name="workflows"
        options={{
          title: t("tabs.automations"),
          tabBarButtonTestID: "tab-workflows",
          tabBarIcon: ({ color }) => <Icon color={color} name="bolt" />,
        }}
      />
      <Tabs.Screen
        name="profile"
        options={{
          title: t("tabs.account"),
          tabBarButtonTestID: "tab-profile",
          tabBarIcon: ({ color }) => <Icon color={color} name="person" />,
        }}
      />
    </Tabs>
  );
}
