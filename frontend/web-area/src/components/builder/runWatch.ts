// Follows the runs of a workflow to report the steps that fail. No component here.
import type { Run, RunDetail } from "../../api/automations";

export type FailedStep = { ref: string; type: string; error: string | null };

/** How a run that just ended went. */
export type RunOutcome = {
  runId: number;
  status: Exclude<Run["status"], "running">;
  failed: FailedStep[];
  /** The refs of the steps that ran well. */
  succeeded: string[];
};

type Source = {
  list: () => Promise<Run[] | null>;
  get: (runId: number) => Promise<RunDetail | null>;
  onRun: (outcome: RunOutcome) => void;
};

/**
 * Reports each run that ends after the first look at the history, once. Runs are told apart by
 * their id, so the clock of the browser plays no part. A failed request is tried again at the next
 * poll.
 */
export function createRunWatcher({ list, get, onRun }: Source) {
  let handled: Set<number> | null = null;
  let latestId = 0;
  let current: Promise<void> | null = null;
  let isStopped = false;

  const look = async () => {
    const runs = await list();
    if (!runs || isStopped) return;
    for (const run of runs) latestId = Math.max(latestId, run.id);
    // First look: what already ended is old news.
    if (!handled) {
      handled = new Set(runs.filter((run) => run.status !== "running").map((run) => run.id));
      return;
    }
    // Oldest first, so a later success comes after the failure it makes up for.
    for (const { id, status } of [...runs].sort((a, b) => a.id - b.id)) {
      if (status === "running" || handled.has(id)) continue;
      let steps: RunDetail["steps"] = [];
      if (status !== "success") {
        const detail = await get(id);
        if (isStopped) return;
        if (!detail) continue;
        steps = detail.steps;
      }
      handled.add(id);
      onRun({
        runId: id,
        status,
        failed: steps
          .filter((step) => step.status === "failed")
          .map((step) => ({ ref: step.node_ref, type: step.type, error: step.error })),
        succeeded: steps.filter((step) => step.status === "success").map((step) => step.node_ref),
      });
    }
  };

  return {
    /** Looks at the history. A call made during another one waits for it instead. */
    poll(): Promise<void> {
      current ??= look().finally(() => {
        current = null;
      });
      return current;
    },
    /** The id of the newest run seen, 0 before any. */
    latestId: () => latestId,
    stop() {
      isStopped = true;
    },
  };
}

/** Where the failures are shown: `add` answers the key that `close` takes. */
type Notifier = {
  add: (title: string, description?: string) => string;
  close: (key: string) => void;
};

/** The id under which an interrupted run is told, as no step can have an empty id. */
export const INTERRUPTED = "";

/**
 * Keeps at most one notice per step: a step that fails every minute must not pile them up, and a
 * step that runs well again must not leave an old one behind.
 */
export function createNotices({ add, close }: Notifier) {
  const open = new Map<string, { key: string; runId: number }>();

  return {
    /** Replaces the notice of `id`, unless it already tells about a newer run. */
    show(id: string, runId: number, title: string, description?: string) {
      const previous = open.get(id);
      if (previous && previous.runId > runId) return;
      if (previous) close(previous.key);
      open.set(id, { key: add(title, description), runId });
    },
    /** Closes what a later run made out of date. */
    settle({ runId, status, succeeded }: RunOutcome) {
      for (const [id, notice] of open) {
        if (notice.runId < runId && (status === "success" || succeeded.includes(id))) {
          close(notice.key);
          open.delete(id);
        }
      }
    },
  };
}

/** What `startPolling` needs of `document`. */
type Page = Pick<Document, "hidden" | "addEventListener" | "removeEventListener">;

/**
 * Calls `poll` at once, then again `delay` ms after each answer, while the page is visible.
 * Returns the function that stops it.
 */
export function startPolling(poll: () => Promise<void>, delay: number, page: Page): () => void {
  let timer: ReturnType<typeof setTimeout> | undefined;
  let isBusy = false;
  let isStopped = false;

  const tick = async () => {
    clearTimeout(timer);
    if (isStopped || isBusy || page.hidden) return;
    isBusy = true;
    try {
      await poll();
    } catch {
      // Quiet: the next poll tries again.
    }
    isBusy = false;
    if (!isStopped && !page.hidden) timer = setTimeout(() => void tick(), delay);
  };
  const onVisibility = () => void tick();

  page.addEventListener("visibilitychange", onVisibility);
  void tick();
  return () => {
    isStopped = true;
    clearTimeout(timer);
    page.removeEventListener("visibilitychange", onVisibility);
  };
}

/** Which steps of the canvas are outlined as failed. */
export type Marks = {
  /** Step id -> the run in which it failed, and its type then. */
  failed: Record<string, { runId: number; type: string }>;
  /** Step id -> the newest run seen when the user last changed it: up to there, it is another step. */
  changed: Record<string, number>;
  /** The newest run that succeeded. */
  succeeded: number;
};

export const noMarks: Marks = { failed: {}, changed: {}, succeeded: 0 };

type Step = { id: string; type: string };

/**
 * True when the failure is about a step still on the canvas: ids are reused after a deletion, and
 * a step the user changed since is no longer the one that ran.
 */
export function isAbout(marks: Marks, runId: number, failed: FailedStep, steps: Step[]): boolean {
  return (
    steps.some((step) => step.id === failed.ref && step.type === failed.type) &&
    runId > (marks.changed[failed.ref] ?? 0)
  );
}

/** The marks once a run ended. */
export function applyRun(marks: Marks, { runId, status, failed, succeeded }: RunOutcome): Marks {
  const isSuccess = status === "success";
  // A success clears what failed before it; a failed run, the steps that ran well this time.
  const kept = Object.entries(marks.failed).filter(
    ([ref, mark]) => mark.runId > runId || !(isSuccess || succeeded.includes(ref)),
  );
  const next = Object.fromEntries(kept);
  // A run that ends after a newer one succeeded is out of date.
  if (runId > marks.succeeded) {
    for (const { ref, type } of failed) {
      if (runId > (marks.changed[ref] ?? 0) && runId > (next[ref]?.runId ?? 0)) next[ref] = { runId, type };
    }
  }
  return { ...marks, failed: next, succeeded: isSuccess ? Math.max(marks.succeeded, runId) : marks.succeeded };
}

/** The marks once the user changed or deleted the step `id`. */
export function forgetStep(marks: Marks, id: string, latestRunId: number): Marks {
  const failed = { ...marks.failed };
  delete failed[id];
  return { ...marks, failed, changed: { ...marks.changed, [id]: latestRunId } };
}
