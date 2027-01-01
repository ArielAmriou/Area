import { useEffect, useEffectEvent, useRef } from "react";
import { getRun, listRuns } from "../../api/automations";
import { createRunWatcher, startPolling, type RunOutcome } from "./runWatch";

/** Time between two looks at the history of an open automation. */
const POLL_MS = 3000;

/** Watches the runs of the workflow while the component is mounted. */
export function useRunWatch(workflowId: number, onRun: (outcome: RunOutcome) => void) {
  const watcher = useRef<ReturnType<typeof createRunWatcher>>(null);
  const report = useEffectEvent(onRun);

  useEffect(() => {
    const created = createRunWatcher({
      list: () => listRuns(workflowId),
      get: (runId) => getRun(workflowId, runId),
      onRun: (outcome) => report(outcome),
    });
    watcher.current = created;
    const stop = startPolling(created.poll, POLL_MS, document);
    return () => {
      stop();
      created.stop();
    };
  }, [workflowId]);

  return watcher;
}
