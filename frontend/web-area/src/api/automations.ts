import { client } from "./client";
import type { FlowStep } from "../components/automations/ServiceFlow";
import type { components } from "./schema";

export type Workflow = components["schemas"]["WorkflowRead"];

export type AutomationStatus = "failed" | "retrying" | "succeeded" | "scheduled";

/** One row of the automations list. */
export type Automation = {
  id: string;
  name: string;
  steps: FlowStep[];
  isOn: boolean;
  /** Result of the last run. Absent when unknown: the row then shows "On". */
  status?: AutomationStatus;
  /** Status label, such as "Retrying (2 of 3)". */
  statusLabel?: string;
  /** Text after the status, such as "12 min ago". */
  detail: string;
  /** Text after "Off" when the automation is turned off. */
  offDetail?: string;
};

export type Idea = { id: string; title: string; steps: FlowStep[] };

const relativeTime = new Intl.RelativeTimeFormat("en", { numeric: "auto" });

const units: [Intl.RelativeTimeFormatUnit, number][] = [
  ["year", 365 * 24 * 3600],
  ["month", 30 * 24 * 3600],
  ["week", 7 * 24 * 3600],
  ["day", 24 * 3600],
  ["hour", 3600],
  ["minute", 60],
];

/** "3 days ago", "yesterday", "now". */
function timeAgo(isoDate: string): string {
  const seconds = (new Date(isoDate).getTime() - Date.now()) / 1000;
  for (const [unit, size] of units) {
    if (Math.abs(seconds) >= size) return relativeTime.format(Math.round(seconds / size), unit);
  }
  return relativeTime.format(0, "second");
}

/**
 * A workflow of the server, as a row of the list. The server does not send the services of a
 * workflow nor its last run yet, so the row has no tiles and no run status.
 */
export function toAutomation(workflow: Workflow): Automation {
  return {
    id: String(workflow.id),
    name: workflow.name,
    steps: [],
    isOn: workflow.enable,
    detail: `updated ${timeAgo(workflow.updated_at)}`,
  };
}

/** The workflows of the signed-in account, or null if the server can't be reached. */
export async function listWorkflows(): Promise<Workflow[] | null> {
  try {
    const { data } = await client.GET("/workflows/");
    return data ?? null;
  } catch {
    return null;
  }
}

export type WorkflowFull = components["schemas"]["WorkflowFull"];

/**
 * The workflow `id` of the signed-in account, with its trigger and its REActions: undefined if it
 * has none with this id, null if the server can't be reached.
 */
export async function getWorkflow(id: number): Promise<WorkflowFull | undefined | null> {
  try {
    const { data, response } = await client.GET("/workflows/{workflow_id}", {
      params: { path: { workflow_id: id } },
    });
    if (data) return data;
    return response.status === 404 ? undefined : null;
  } catch {
    return null;
  }
}

/**
 * Creates an empty workflow. Answers the HTTP status (201 on success) and the new workflow.
 * Throws only when the server can't be reached.
 */
export async function createWorkflow(name: string): Promise<{ status: number; workflow?: Workflow }> {
  const { data, response } = await client.POST("/workflows/", { body: { name } });
  return { status: response.status, workflow: data };
}

export type CatalogItem = components["schemas"]["CatalogItem"];
export type ReactionNode = components["schemas"]["ReactionNode"];
export type ActionNode = components["schemas"]["ActionNode"];

/** The triggers a workflow can start from, or null if the server can't be reached. */
export async function listActions(): Promise<CatalogItem[] | null> {
  try {
    const { data } = await client.GET("/actions");
    return data ?? null;
  } catch {
    return null;
  }
}

/** The REActions a step can run, or null if the server can't be reached. */
export async function listReactions(): Promise<CatalogItem[] | null> {
  try {
    const { data } = await client.GET("/reactions");
    return data ?? null;
  } catch {
    return null;
  }
}

export type SaveResult =
  | { ok: true; workflow: WorkflowFull }
  /**
   * `step`: what the server refused, when it says: "action" for the trigger, or the index of a
   * REAction.
   */
  | { ok: false; status: number; message?: string; step?: "action" | number };

type ErrorDetail = { loc?: (string | number)[]; msg?: string }[] | string;

/** Which part of the body the server refused: "action", the index of a REAction, or undefined. */
function refusedStep(loc: (string | number)[] | undefined): "action" | number | undefined {
  if (loc?.[1] === "action") return "action";
  if (loc?.[1] === "reactions" && typeof loc[2] === "number") return loc[2];
  return undefined;
}

/**
 * Saves a workflow: name, switch, trigger and its REActions, which replace all the saved ones.
 * `action`: null removes the trigger, absent keeps the saved one. Throws only when the server
 * can't be reached.
 */
export async function saveWorkflow(
  id: number,
  update: { name: string; enable: boolean; action?: ActionNode | null; reactions: ReactionNode[] },
): Promise<SaveResult> {
  const { data, error, response } = await client.PUT("/workflows/{workflow_id}", {
    params: { path: { workflow_id: id } },
    body: update,
  });
  if (data) return { ok: true, workflow: data };
  const detail = (error as { detail?: ErrorDetail } | undefined)?.detail;
  const first = Array.isArray(detail) ? detail[0] : undefined;
  return { ok: false, status: response.status, message: first?.msg, step: refusedStep(first?.loc) };
}

/**
 * Turns a workflow on or off. The server only changes the switch along with the REActions, so the
 * saved ones are read first and sent back as they are. The trigger is left out, so it is kept.
 * Answers true on success.
 */
export async function setWorkflowOn(id: number, enable: boolean): Promise<boolean> {
  const workflow = await getWorkflow(id);
  if (!workflow) return false;
  try {
    const result = await saveWorkflow(id, {
      name: workflow.name,
      enable,
      reactions: workflow.reactions,
    });
    return result.ok;
  } catch {
    return false;
  }
}

/**
 * Deletes a workflow with its trigger and its steps. Answers the HTTP status (204 on success).
 * Throws only when the server can't be reached.
 */
export async function deleteWorkflow(id: number): Promise<number> {
  const { response } = await client.DELETE("/workflows/{workflow_id}", {
    params: { path: { workflow_id: id } },
  });
  return response.status;
}

/**
 * Runs the saved REActions of a workflow once, now (manual trigger), even if it is turned off.
 * Answers the HTTP status: 202 when the run started, 409 when the workflow has no REAction. Throws
 * only when the server can't be reached.
 */
export async function runWorkflow(id: number): Promise<number> {
  const { response } = await client.POST("/workflows/{workflow_id}/run", {
    params: { path: { workflow_id: id } },
  });
  return response.status;
}
