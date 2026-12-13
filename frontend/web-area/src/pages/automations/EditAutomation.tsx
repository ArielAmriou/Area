import { useEffect, useState } from "react";
import { Button, Input, Label, TextField } from "@heroui/react";
import { Link as RouterLink, useLocation, useParams } from "react-router";
import {
  getWorkflow,
  listReactions,
  saveWorkflow,
  type CatalogItem,
  type Workflow,
} from "../../api/automations";
import { serviceLook } from "../../api/services";
import BuilderCanvas, { type CanvasStep } from "../../components/builder/BuilderCanvas";
import StepPanel, { TriggerPanel, type Step } from "../../components/builder/StepPanel";
import FormAlert from "../../components/form/FormAlert";
import AppLayout from "../../components/layout/AppLayout";
import Icon from "../../components/ui/Icon";
import { iconButton, primaryButton, secondaryButton } from "../../components/ui/styles";
import { initialsOf, useCurrentUser } from "../../hooks/useCurrentUser";

const TRIGGER_ID = "trigger";

const timeFormat = new Intl.DateTimeFormat("en", { hour: "numeric", minute: "2-digit" });

/** Error of a save: a message, and the step it is about when the server says which one. */
type SaveError = { message: string; stepId?: string };

function Editor({ workflow, reactions, isNew }: { workflow: Workflow; reactions: CatalogItem[]; isNew: boolean }) {
  const [name, setName] = useState(workflow.name);
  const [isRenaming, setRenaming] = useState(false);
  const [isOn, setOn] = useState(workflow.enable);
  const [steps, setSteps] = useState<Step[]>([]);
  // The server does not send the saved steps: until a save from this page, they are unknown.
  const [stepsKnown, setStepsKnown] = useState(isNew);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [isPending, setPending] = useState(false);
  const [savedAt, setSavedAt] = useState<Date | null>(null);
  const [error, setError] = useState<SaveError | null>(null);

  const save = async (enable: boolean) => {
    const empty = steps.findIndex((step) => step.type === "");
    if (empty !== -1) {
      setError({ message: `Step ${empty + 2}: choose what it does.`, stepId: steps[empty].id });
      setSelectedId(steps[empty].id);
      return;
    }
    setError(null);
    setPending(true);
    try {
      const result = await saveWorkflow(workflow.id, {
        name,
        enable,
        reactions: steps.map(({ type, params }) => ({ type, params })),
      });
      if (result.ok) {
        setOn(result.workflow.enable);
        setSavedAt(new Date());
        setStepsKnown(true);
        return;
      }
      const step = result.step !== undefined ? steps[result.step] : undefined;
      if (step) {
        setError({ message: `Step ${result.step! + 2}: ${result.message ?? "check its settings."}`, stepId: step.id });
        setSelectedId(step.id);
      } else if (result.status === 422) {
        setError({ message: result.message ?? "The name can't be used. Try another one." });
      } else {
        setError({ message: "Something went wrong. Try again." });
      }
    } catch {
      setError({ message: "Can't reach the server. Try again." });
    } finally {
      setPending(false);
    }
  };

  const addStep = (index: number) => {
    const step: Step = { id: crypto.randomUUID(), type: "", params: {} };
    setSteps([...steps.slice(0, index), step, ...steps.slice(index)]);
    setSelectedId(step.id);
  };

  const canvasSteps: CanvasStep[] = steps.map((step) => {
    const item = reactions.find((reaction) => reaction.key === step.type);
    return {
      id: step.id,
      title: item?.name ?? "Choose an action",
      tile: item ? serviceLook(item.service).tile : undefined,
      error: error?.stepId === step.id ? "Check this step" : undefined,
    };
  });
  const selectedIndex = steps.findIndex((step) => step.id === selectedId);

  return (
    <>
      <div className="flex flex-col gap-3 px-4 py-4 sm:px-8">
        <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3">
          <div className="flex min-w-0 items-center gap-2">
            <RouterLink
              aria-label="Back to my automations"
              className={`${iconButton} border-2 border-edge bg-surface`}
              data-tip="Back"
              to="/"
            >
              <Icon name="arrowLeft" />
            </RouterLink>
            {isRenaming ? (
              <>
                <h1 className="sr-only">Edit the automation</h1>
                <TextField
                  aria-label="Name of the automation"
                  className="ml-2 w-80 max-w-full"
                  maxLength={50}
                  value={name}
                  onChange={setName}
                >
                  <Label className="sr-only">Name of the automation</Label>
                  <Input autoFocus className="h-12 text-[19px] font-bold" />
                </TextField>
                <button
                  aria-label="Confirm the name"
                  className={`${iconButton} border-2 border-edge bg-surface`}
                  data-tip="Confirm"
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
                  aria-label="Rename"
                  className={iconButton}
                  data-tip="Rename"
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
              {isOn ? "On" : "Off"}
            </span>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <span aria-live="polite" className="mr-2 text-sm text-muted">
              {savedAt && `Saved at ${timeFormat.format(savedAt)}`}
            </span>
            <Button
              className={`${secondaryButton} bg-surface px-6`}
              isDisabled={isRenaming}
              isPending={isPending}
              variant="outline"
              onPress={() => void save(isOn)}
            >
              Save
            </Button>
            <Button
              className={isOn ? `${secondaryButton} bg-surface px-6` : primaryButton}
              isDisabled={isRenaming || isPending}
              variant={isOn ? "outline" : "primary"}
              onPress={() => void save(!isOn)}
            >
              {!isOn && <Icon small name="bolt" />}
              {isOn ? "Turn off" : "Turn on"}
            </Button>
          </div>
        </div>

        <div aria-live="polite" className="flex flex-col gap-3">
          {error && <FormAlert message={error.message} />}
          {!stepsKnown && (
            <div className="flex items-center gap-3 rounded-[10px] border border-warning bg-warning-soft py-3 pr-4 pl-4 text-sm">
              <span className="text-warning">
                <Icon name="warning" />
              </span>
              <p className="grow">
                Steps saved before aren't shown: the server doesn't send them yet. Saving replaces them with the steps
                below.
              </p>
            </div>
          )}
        </div>
      </div>

      <div className="flex grow flex-wrap items-start gap-8 border-t border-separator bg-sunken p-8 max-sm:p-4">
        <div className="min-w-0 flex-[999_1_560px]">
          <BuilderCanvas
            selectedId={selectedId}
            steps={canvasSteps}
            trigger={{ id: TRIGGER_ID, title: "Choose what starts it" }}
            onAdd={addStep}
            onSelect={setSelectedId}
          />
        </div>
        <div className="max-w-110 flex-[1_1_380px]">
          {selectedId === TRIGGER_ID && <TriggerPanel onClose={() => setSelectedId(null)} />}
          {selectedIndex !== -1 && (
            <StepPanel
              error={error?.stepId === selectedId ? error.message : undefined}
              number={selectedIndex + 2}
              reactions={reactions}
              step={steps[selectedIndex]}
              onChange={(step) => {
                setSteps(steps.map((s) => (s.id === step.id ? step : s)));
                if (error?.stepId === step.id) setError(null);
              }}
              onClose={() => setSelectedId(null)}
              onDelete={() => {
                setSteps(steps.filter((s) => s.id !== selectedId));
                setSelectedId(null);
                if (error?.stepId === selectedId) setError(null);
              }}
            />
          )}
          {selectedId === null && (
            <p className="text-sm text-muted">Select a step to change its settings, or add one with +.</p>
          )}
        </div>
      </div>
    </>
  );
}

/** The automation editor (design 5): its steps on a canvas, and the settings of the selected one. */
function EditAutomation() {
  const user = useCurrentUser();
  const { id } = useParams();
  const location = useLocation();
  const isNew = (location.state as { isNew?: boolean } | null)?.isNew === true;
  // undefined while loading, null when the server can't be reached.
  const [loaded, setLoaded] = useState<
    { workflow: Workflow | undefined; reactions: CatalogItem[] } | null | undefined
  >(undefined);

  useEffect(() => {
    let ignore = false;
    Promise.all([getWorkflow(Number(id)), listReactions()]).then(([workflow, reactions]) => {
      if (ignore) return;
      setLoaded(workflow === null || reactions === null ? null : { workflow, reactions });
    });
    return () => {
      ignore = true;
    };
  }, [id]);

  return (
    <AppLayout fullWidth initials={user ? initialsOf(user.email) : "…"}>
      {loaded === null && (
        <div className="p-8">
          <FormAlert message="Can't load the automation. Check your connection and reload the page." />
        </div>
      )}
      {loaded && !loaded.workflow && (
        <div className="flex flex-col items-start gap-4 p-8">
          <FormAlert message="This automation doesn't exist, or it belongs to another account." />
          <RouterLink className="font-semibold text-link underline underline-offset-4" to="/">
            Back to my automations
          </RouterLink>
        </div>
      )}
      {loaded?.workflow && (
        // key: another automation starts a fresh editor.
        <Editor key={loaded.workflow.id} isNew={isNew} reactions={loaded.reactions} workflow={loaded.workflow} />
      )}
    </AppLayout>
  );
}

export default EditAutomation;
