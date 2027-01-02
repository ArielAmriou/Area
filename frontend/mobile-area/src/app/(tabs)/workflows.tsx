import { router } from "expo-router";
import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { ActivityIndicator, FlatList, Pressable, RefreshControl, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { logout } from "@/api/auth";
import { listWorkflows, setWorkflowOn, type Workflow } from "@/api/workflows";
import { Button } from "@/components/Button";
import { ScreenTitle } from "@/components/ScreenTitle";
import { Switch } from "@/components/Switch";
import { timeAgo } from "@/i18n/format";
import { useLanguage } from "@/i18n/useLanguage";
import { colors, radius, space, targetMin } from "@/theme";

type Notice = { kind: "info" | "error"; text: string; undo?: () => void };

type LoadResult = Awaited<ReturnType<typeof listWorkflows>> | "unreachable";

async function fetchWorkflows(): Promise<LoadResult> {
  try {
    return await listWorkflows();
  } catch {
    return "unreachable";
  }
}

/** The automations of the account, with a switch to turn each one on or off. */
export default function Workflows() {
  const { t } = useTranslation();
  const [workflows, setWorkflows] = useState<Workflow[] | null>(null);
  const [loadError, setLoadError] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [busy, setBusy] = useState<ReadonlySet<number>>(new Set());
  const [notice, setNotice] = useState<Notice | null>(null);

  // The token expired or was revoked: forget it and go back to the login screen.
  const backToLogin = useCallback(async () => {
    await logout();
    router.replace("/login");
  }, []);

  const apply = useCallback(
    (result: LoadResult) => {
      if (Array.isArray(result)) {
        setWorkflows(result);
        setLoadError(false);
      } else if (result !== "unreachable" && result.status === 401) {
        backToLogin();
      } else {
        setLoadError(true);
      }
    },
    [backToLogin],
  );

  useEffect(() => {
    fetchWorkflows().then(apply);
  }, [apply]);

  const load = async () => apply(await fetchWorkflows());

  const onRefresh = async () => {
    setRefreshing(true);
    await load();
    setRefreshing(false);
  };

  const setOn = (id: number, enable: boolean) =>
    setWorkflows((list) => list?.map((w) => (w.id === id ? { ...w, enable } : w)) ?? null);

  const toggle = async (workflow: Workflow, enable: boolean) => {
    setBusy((ids) => new Set(ids).add(workflow.id));
    setOn(workflow.id, enable);
    setNotice(null);
    const ok = await setWorkflowOn(workflow.id, enable);
    setBusy((ids) => {
      const next = new Set(ids);
      next.delete(workflow.id);
      return next;
    });
    if (!ok) {
      setOn(workflow.id, !enable);
      setNotice({
        kind: "error",
        text: t(enable ? "workflows.cantTurnOn" : "workflows.cantTurnOff", { name: workflow.name }),
      });
      return;
    }
    setNotice({
      kind: "info",
      text: t(enable ? "workflows.turnedOn" : "workflows.turnedOff", { name: workflow.name }),
      undo: () => toggle(workflow, !enable),
    });
  };

  return (
    <SafeAreaView edges={["top", "left", "right"]} style={[styles.screen, { backgroundColor: colors.bg }]}>
      <ScreenTitle>{t("workflows.title")}</ScreenTitle>

      {workflows === null ? (
        <View style={styles.center}>
          {loadError ? (
            <>
              <Text style={[styles.body, styles.centerText, { color: colors.ink }]}>
                {t("workflows.loadError")}
              </Text>
              <Button label={t("common.tryAgain")} onPress={load} variant="secondary" />
            </>
          ) : (
            <ActivityIndicator accessibilityLabel={t("common.loading")} color={colors.ink} />
          )}
        </View>
      ) : (
        <FlatList
          contentContainerStyle={styles.list}
          data={workflows}
          keyExtractor={(workflow) => String(workflow.id)}
          ListEmptyComponent={
            <Text style={[styles.body, styles.centerText, { color: colors.ink }]}>{t("workflows.empty")}</Text>
          }
          ListFooterComponent={
            <View style={styles.footer}>
              <Text style={[styles.small, styles.centerText, { color: colors.inkMuted }]}>
                {t("workflows.useWeb")}
              </Text>
            </View>
          }
          ListHeaderComponent={notice ? <NoticeBar notice={notice} /> : undefined}
          refreshControl={<RefreshControl onRefresh={onRefresh} refreshing={refreshing} tintColor={colors.ink} />}
          renderItem={({ item }) => (
            <WorkflowCard busy={busy.has(item.id)} onToggle={toggle} workflow={item} />
          )}
        />
      )}
    </SafeAreaView>
  );
}

type CardProps = {
  workflow: Workflow;
  busy: boolean;
  onToggle: (workflow: Workflow, enable: boolean) => void;
};

function WorkflowCard({ workflow, busy, onToggle }: CardProps) {
  const { t } = useTranslation();
  const language = useLanguage();
  return (
    <View
      style={[
        styles.card,
        { backgroundColor: colors.surface, borderColor: colors.ink, boxShadow: `5px 5px 0 ${colors.ink}` },
      ]}
      testID={`workflow-${workflow.id}`}
    >
      <View style={styles.cardText}>
        <Text accessibilityRole="header" style={[styles.cardTitle, { color: colors.ink }]}>
          {workflow.name}
        </Text>
        <Text style={styles.small}>
          <Text style={[styles.strong, { color: workflow.enable ? colors.success : colors.inkMuted }]}>
            {workflow.enable ? t("workflows.on") : t("workflows.off")}
          </Text>
          <Text style={{ color: colors.inkMuted }}>
            {t("workflows.updated", { when: timeAgo(workflow.updated_at, language) })}
          </Text>
        </Text>
      </View>
      <Switch
        disabled={busy}
        label={workflow.name}
        onValueChange={(enable) => onToggle(workflow, enable)}
        value={workflow.enable}
      />
    </View>
  );
}

function NoticeBar({ notice }: { notice: Notice }) {
  const { t } = useTranslation();
  const error = notice.kind === "error";
  return (
    <View
      accessibilityLiveRegion="polite"
      accessibilityRole={error ? "alert" : "text"}
      style={[
        styles.notice,
        error
          ? { borderColor: colors.danger, backgroundColor: colors.dangerSoft }
          : { borderColor: colors.primary, backgroundColor: colors.primarySoft },
      ]}
    >
      <Text style={[styles.body, styles.noticeText, { color: colors.ink }]}>{notice.text}</Text>
      {notice.undo && (
        <Pressable accessibilityRole="button" onPress={notice.undo} style={styles.undo}>
          <Text style={[styles.strong, styles.underline, { color: colors.primary }]}>{t("workflows.undo")}</Text>
        </Pressable>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1 },
  center: { flex: 1, justifyContent: "center", padding: space[4], gap: space[6] },
  list: { padding: space[4], gap: space[4], flexGrow: 1 },
  card: {
    flexDirection: "row",
    alignItems: "center",
    gap: space[3],
    paddingVertical: space[3],
    paddingLeft: space[4],
    paddingRight: space[2],
    borderWidth: 2,
    borderRadius: radius.lg,
  },
  cardText: { flex: 1, gap: space[1] },
  cardTitle: { fontSize: 17, lineHeight: 24, fontWeight: "600" },
  notice: {
    flexDirection: "row",
    alignItems: "center",
    gap: space[2],
    paddingLeft: space[4],
    paddingRight: space[1],
    paddingVertical: space[1],
    minHeight: targetMin,
    borderWidth: 2,
    borderRadius: radius.md,
  },
  noticeText: { flex: 1 },
  undo: { minWidth: targetMin, minHeight: targetMin, paddingHorizontal: space[3], justifyContent: "center" },
  footer: { gap: space[4], marginTop: space[4] },
  body: { fontSize: 16, lineHeight: 24 },
  small: { fontSize: 14, lineHeight: 20 },
  strong: { fontSize: 14, lineHeight: 20, fontWeight: "600" },
  underline: { textDecorationLine: "underline" },
  centerText: { textAlign: "center" },
});
