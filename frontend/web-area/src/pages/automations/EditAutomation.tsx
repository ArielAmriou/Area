import { useEffect, useState } from "react";
import { Button, Input, Label, TextField, ToastQueue } from "@heroui/react";
import { useTranslation } from "react-i18next";
import { Link as RouterLink, useNavigate, useParams } from "react-router";
import {
  deleteWorkflow,
  getWorkflow,
  listActions,
  listReactions,
  runWorkflow,
  saveWorkflow,
  type CatalogItem,
  type WorkflowFull,
} from "../../api/automations";
import { serviceLook } from "../../api/services";
import { AI_REACTION, placeholderOptions } from "../../components/builder/aiNode";
import BuilderCanvas, { type CanvasStep } from "../../components/builder/BuilderCanvas";
import RunToasts from "../../components/builder/RunToasts";
import {
  INTERRUPTED,
  applyRun,
  createNotices,
  forgetStep,
  isAbout,
  noMarks,
  type RunOutcome,
} from "../../components/builder/runWatch";
import StepPanel, { type Step } from "../../components/builder/StepPanel";
import {
  OUT,
  TRIGGER,
  addParallelStep,
  deleteStep,
  insertStep,
  newStepId,
  stepOrder,
  updateStep,
  type Tree,
} from "../../components/builder/tree";
import { useRunWatch } from "../../components/builder/useRunWatch";
import FormAlert from "../../components/form/FormAlert";
import AppLayout from "../../components/layout/AppLayout";
import ConfirmDialog from "../../components/ui/ConfirmDialog";
import Icon from "../../components/ui/Icon";
import { iconButton, primaryButton, secondaryButton } from "../../components/ui/styles";
import { useCurrentUser } from "../../hooks/useCurrentUser";
import { formatTime } from "../../i18n/format";
import { useLanguage } from "../../i18n/useLanguage";

const TRIGGER_ID = TRIGGER;

/** Error of a save: a message, and the step it is about when the server says which one. */
type SaveError = { message: string; stepId?: string };

type Catalog = { actions: CatalogItem[]; reactions: CatalogItem[] };

function Editor({ workflow, catalog }: { workflow: WorkflowFull; catalog: Catalog }) {
  const { t } = useTranslation();
  const language = useLanguage();
  const [name, setName] = useState(workflow.name);
  const [isRenaming, setRenaming] = useState(false);
  const [isOn, setOn] = useState(workflow.enable);
  // `type` "" while nothing is chosen.
  const [trigger, setTrigger] = useState<Step>({
    id: TRIGGER_ID,
    type: workflow.action?.type ?? "",
    params: workflow.action?.params ?? {},
  });
  const [tree, setTree] = useState<Tree>(() => ({
    steps: workflow.nodes.map(({ id, type, params }) => ({ id, type, params })),
    edges: workflow.edges.map(({ source, target, branch }) => ({ source, target, branch: branch ?? OUT })),
  }));
  const { steps, edges } = tree;
  // Numbers from top to bottom, branch by branch; the trigger is step 1.
  const order = stepOrder(edges);
  const numbers = new Map(order.map((id, i) => [id, i + 2]));
  const numberOf = (id: string) => numbers.get(id) ?? 0;
  const branchesOf = (type: string) => catalog.reactions.find((item) => item.key === type)?.branches ?? [OUT];
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [isPending, setPending] = useState(false);
  const [savedAt, setSavedAt] = useState<Date | null>(null);
  const [isRunning, setRunning] = useState(false);
  const [ranAt, setRanAt] = useState<Date | null>(null);
  const [error, setError] = useState<SaveError | null>(null);
  const [isConfirmingDelete, setConfirmingDelete] = useState(false);
  const [isDeleting, setDeleting] = useState(false);
  const navigate = useNavigate();
  const [toasts] = useState(() => new ToastQueue());
  const [notices] = useState(() =>
    createNotices({
      add: (title, description) => toasts.add({ title, description, variant: "danger" }, { timeout: 0 }),
      close: (key) => toasts.close(key),
    }),
  );
  // The steps that failed in the last runs.
  const [marks, setMarks] = useState(noMarks);

  /** A run ended, started by the trigger or by "Run now": says what failed in it. */
  const onRun = (outcome: RunOutcome) => {
    notices.settle(outcome);
    for (const failed of outcome.failed) {
      const item = catalog.reactions.find((candidate) => candidate.key === failed.type);
      const node = failed.type === AI_REACTION ? t("ai.node") : (item?.name ?? failed.type);
      notices.show(
        failed.ref,
        outcome.runId,
        isAbout(marks, outcome.runId, failed, steps)
          ? t("runs.stepFailed", { number: numberOf(failed.ref), name: node })
          : t("runs.oldStepFailed", { name: node }),
        failed.error ?? t("runs.noReason"),
      );
    }
    if (outcome.status === "dead" && outcome.failed.length === 0) {
      notices.show(INTERRUPTED, outcome.runId, t("runs.interrupted"));
    }
    setMarks((current) => applyRun(current, outcome));
  };
  const watcher = useRunWatch(workflow.id, onRun);
  const forget = (id: string) => setMarks((current) => forgetStep(current, id, watcher.current?.latestId() ?? 0));

  const onDelete = async () => {
    setError(null);
    setDeleting(true);
    try {
      const status = await deleteWorkflow(workflow.id);
      // 404: it was already deleted, from another tab for example.
      if (status === 204 || status === 404) {
        navigate("/", { replace: true });
        return;
      }
      setError({ message: t("editor.cantDelete") });
    } catch {
      setError({ message: t("common.cantReach") });
    } finally {
      setDeleting(false);
      setConfirmingDelete(false);
    }
  };

  /** Saves the automation. Answers true on success; otherwise shows the error. */
  const save = async (enable: boolean): Promise<boolean> => {
    const empty = order.find((id) => steps.find((step) => step.id === id)?.type === "");
    if (empty !== undefined) {
      setError({ message: t("editor.chooseStep", { number: numberOf(empty) }), stepId: empty });
      setSelectedId(empty);
      return false;
    }
    setError(null);
    setPending(true);
    try {
      const result = await saveWorkflow(workflow.id, {
        name,
        enable,
        action: trigger.type ? { type: trigger.type, params: trigger.params } : null,
        nodes: steps.map(({ id, type, params }) => ({ id, type, params })),
        edges,
      });
      if (result.ok) {
        setOn(result.workflow.enable);
        setSavedAt(new Date());
        setRanAt(null);
        return true;
      }
      // The nodes and edges were sent in the order of `steps` and `edges`. An edge is shown on the
      // step it leads to.
      const { part } = result;
      const stepId =
        part?.kind === "action"
          ? TRIGGER_ID
          : part?.kind === "nodes"
            ? steps[part.index]?.id
            : part?.kind === "edges"
              ? edges[part.index]?.target
              : undefined;
      if (stepId) {
        const number = stepId === TRIGGER_ID ? 1 : numberOf(stepId);
        setError({
          message: t("editor.stepError", { number, message: result.message ?? t("editor.checkSettings") }),
          stepId,
        });
        setSelectedId(stepId);
      } else if (result.status === 422) {
        setError({ message: result.message ?? t("newAutomation.nameRefused") });
      } else {
        setError({ message: t("common.somethingWrong") });
      }
    } catch {
      setError({ message: t("common.cantReach") });
    } finally {
      setPending(false);
    }
    return false;
  };

  /** Saves the automation, so the steps on screen are the ones that run, then runs it once now. */
  const runNow = async () => {
    if (steps.length === 0) {
      setError({ message: t("editor.needStep") });
      return;
    }
    setRunning(true);
    try {
      if (!(await save(isOn))) return;
      // The history is read before the run starts, so that even a very quick run counts as new.
      await watcher.current?.poll();
      const status = await runWorkflow(workflow.id);
      if (status === 202) {
        setRanAt(new Date());
      } else if (status === 409) {
        setError({ message: t("editor.needStep") });
      } else {
        setError({ message: t("editor.cantRun") });
      }
    } catch {
      setError({ message: t("common.cantReach") });
    } finally {
      setRunning(false);
    }
  };

  const addStep = (source: string, branch: string, parallel: boolean) => {
    const step: Step = { id: newStepId(steps), type: "", params: {} };
    setTree((parallel ? addParallelStep : insertStep)(tree, source, branch, step));
    setSelectedId(step.id);
  };

  const toCanvas = (step: Step, items: CatalogItem[], empty: string): CanvasStep => {
    const item = items.find((candidate) => candidate.key === step.type);
    return {
      id: step.id,
      title: !item ? empty : item.key === AI_REACTION ? t("ai.node") : item.name,
      tile: item ? serviceLook(item.service).tile : undefined,
      // A refused save comes first: it is about what is on screen now.
      error:
        error?.stepId === step.id
          ? t("editor.checkStep")
          : marks.failed[step.id]?.type === step.type
            ? t("runs.nodeFailed")
            : undefined,
      // A trigger has a single output; an empty step too, until its type is chosen.
      branches: step.id === TRIGGER_ID || !item ? [OUT] : (item.branches ?? [OUT]),
    };
  };
  const canvasSteps = steps.map((step) => toCanvas(step, catalog.reactions, t("editor.chooseAction")));
  const selectedIndex = steps.findIndex((step) => step.id === selectedId);
  const clearError = (id: string) => {
    if (error?.stepId === id) setError(null);
  };

  return (
    <>
      <div className="flex flex-col gap-3 px-4 py-4 sm:px-8">
        <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3">
          <div className="flex min-w-0 items-center gap-2">
            <RouterLink
              aria-label={t("editor.back")}
              className={`${iconButton} border-2 border-edge bg-surface`}
              data-tip={t("editor.backTip")}
              to="/"
            >
              <Icon name="arrowLeft" />
            </RouterLink>
            {isRenaming ? (
              <>
                <h1 className="sr-only">{t("editor.editTitle")}</h1>
                <TextField
                  aria-label={t("editor.nameLabel")}
                  className="ml-2 w-80 max-w-full"
                  maxLength={50}
                  value={name}
                  onChange={setName}
                >
                  <Label className="sr-only">{t("editor.nameLabel")}</Label>
                  <Input autoFocus className="h-12 text-[19px] font-bold" />
                </TextField>
                <button
                  aria-label={t("editor.confirmName")}
                  className={`${iconButton} border-2 border-edge bg-surface`}
                  data-tip={t("editor.confirmTip")}
                  disabled={name.trim() === ""}
                  type="button"
                  onClick={() => setRenaming(false)}
                >
                  <Icon name="check" />
                </button>
              </>
            ) : (
              <>
                <h1 className="ml-2 truncate text-xl font-bold tracking-tight">{name}</h1>
                <button
                  aria-label={t("editor.rename")}
                  className={iconButton}
                  data-tip={t("editor.rename")}
                  type="button"
                  onClick={() => setRenaming(true)}
                >
                  <Icon small name="pencil" />
                </button>
              </>
            )}
            <span
              className={`ml-2 inline-flex items-center gap-1 rounded-[6px] border py-0.5 pr-2 pl-1 text-[13px] leading-5 font-semibold whitespace-nowrap ${
                isOn ? "border-success bg-success-soft text-success" : "border-muted bg-sunken text-muted"
              }`}
            >
              <Icon small name={isOn ? "success" : "paused"} />
              {isOn ? t("automations.on") : t("automations.off")}
            </span>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <span aria-live="polite" className="mr-2 text-sm text-muted">
              {ranAt
                ? t("editor.runStarted", { time: formatTime(ranAt, language) })
                : savedAt && t("editor.savedAt", { time: formatTime(savedAt, language) })}
            </span>
            <Button
              className={`${secondaryButton} bg-surface px-6`}
              isDisabled={isRenaming || isPending}
              isPending={isRunning}
              variant="outline"
              onPress={() => void runNow()}
            >
              <Icon small name="play" />
              {t("editor.runNow")}
            </Button>
            <Button
              className={`${secondaryButton} bg-surface px-6`}
              isDisabled={isRenaming || isRunning}
              isPending={isPending && !isRunning}
              variant="outline"
              onPress={() => void save(isOn)}
            >
              {t("editor.save")}
            </Button>
            <Button
              className={isOn ? `${secondaryButton} bg-surface px-6` : primaryButton}
              isDisabled={isRenaming || isPending || isRunning}
              variant={isOn ? "outline" : "primary"}
              onPress={() => void save(!isOn)}
            >
              {!isOn && <Icon small name="bolt" />}
              {isOn ? t("switch.turnOff") : t("switch.turnOn")}
            </Button>
            <button
              aria-label={t("editor.deleteLabel")}
              className={`${iconButton} tip-end border-2 border-edge bg-surface`}
              data-tip={t("automations.deleteTip")}
              disabled={isRenaming || isPending}
              type="button"
              onClick={() => setConfirmingDelete(true)}
            >
              <Icon name="trash" />
            </button>
          </div>
        </div>

        <div aria-live="polite" className="flex flex-col gap-3">
          {error && <FormAlert message={error.message} />}
        </div>
      </div>

      <div className="flex grow flex-wrap items-start gap-8 border-t border-separator bg-sunken p-8 max-sm:p-4">
        <div className="min-w-0 flex-[999_1_560px]">
          <BuilderCanvas
            edges={edges}
            numbers={numbers}
            selectedId={selectedId}
            steps={canvasSteps}
            trigger={toCanvas(trigger, catalog.actions, t("editor.chooseTrigger"))}
            onAddParallel={(source, branch) => addStep(source, branch, true)}
            onInsert={(source, branch) => addStep(source, branch, false)}
            onSelect={setSelectedId}
          />
        </div>
        <div className="max-w-110 flex-[1_1_380px]">
          {selectedId === TRIGGER_ID && (
            <StepPanel
              error={error?.stepId === TRIGGER_ID ? error.message : undefined}
              items={catalog.actions}
              kind="When"
              number={1}
              step={trigger}
              onChange={(step) => {
                setTrigger(step);
                clearError(TRIGGER_ID);
              }}
              onClose={() => setSelectedId(null)}
              onDelete={() => {
                setTrigger({ id: TRIGGER_ID, type: "", params: {} });
                clearError(TRIGGER_ID);
              }}
            />
          )}
          {selectedIndex !== -1 && (
            <StepPanel
              error={error?.stepId === selectedId ? error.message : undefined}
              items={catalog.reactions}
              kind="Then"
              number={numberOf(steps[selectedIndex].id)}
              placeholders={placeholderOptions(tree, steps[selectedIndex].id, trigger.type, numbers)}
              step={steps[selectedIndex]}
              onChange={(step) => {
                setTree(updateStep(tree, step, branchesOf(step.type)));
                forget(step.id);
                clearError(step.id);
              }}
              onClose={() => setSelectedId(null)}
              onDelete={() => {
                setTree(deleteStep(tree, steps[selectedIndex].id));
                forget(steps[selectedIndex].id);
                setSelectedId(null);
                clearError(steps[selectedIndex].id);
              }}
            />
          )}
          {selectedId === null && (
            <p className="text-sm text-muted">
              {t("editor.selectHint")}
            </p>
          )}
        </div>
      </div>

      <RunToasts queue={toasts} />

      <ConfirmDialog
        confirmLabel={t("common.delete")}
        isOpen={isConfirmingDelete}
        isPending={isDeleting}
        title={t("automations.confirmTitle")}
        onConfirm={() => void onDelete()}
        onOpenChange={setConfirmingDelete}
      >
        <p>
          <strong>{name}</strong> {t("automations.confirmText")}
        </p>
      </ConfirmDialog>
    </>
  );
}

/** The automation editor (design 5): its steps on a canvas, and the settings of the selected one. */
function EditAutomation() {
  const { t } = useTranslation();
  const user = useCurrentUser();
  const { id } = useParams();
  // undefined while loading, null when the server can't be reached.
  const [loaded, setLoaded] = useState<{ workflow: WorkflowFull | undefined; catalog: Catalog } | null | undefined>(
    undefined,
  );

  useEffect(() => {
    let ignore = false;
    Promise.all([getWorkflow(Number(id)), listActions(), listReactions()]).then(([workflow, actions, reactions]) => {
      if (ignore) return;
      setLoaded(
        workflow === null || actions === null || reactions === null ? null : { workflow, catalog: { actions, reactions } },
      );
    });
    return () => {
      ignore = true;
    };
  }, [id]);

  return (
    <AppLayout fullWidth user={user}>
      {loaded === null && (
        <div className="p-8">
          <FormAlert message={t("editor.loadError")} />
        </div>
      )}
      {loaded && !loaded.workflow && (
        <div className="flex flex-col items-start gap-4 p-8">
          <FormAlert message={t("editor.notFound")} />
          <RouterLink className="font-semibold text-link underline underline-offset-4" to="/">
            {t("editor.back")}
          </RouterLink>
        </div>
      )}
      {loaded?.workflow && (
        // key: another automation starts a fresh editor.
        <Editor key={loaded.workflow.id} catalog={loaded.catalog} workflow={loaded.workflow} />
      )}
    </AppLayout>
  );
}

export default EditAutomation;
