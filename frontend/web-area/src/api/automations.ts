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

/** The workflow `id` of the signed-in account: undefined if it has none with this id, null if the server can't be reached. */
export async function getWorkflow(id: number): Promise<Workflow | undefined | null> {
  // The server has no route for one workflow yet: it is picked from the list.
  const list = await listWorkflows();
  return list && list.find((workflow) => workflow.id === id);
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
  | { ok: true; workflow: Workflow }
  /** `step`: index of the REAction the server refused, when it says which one. */
  | { ok: false; status: number; message?: string; step?: number };

type ErrorDetail = { loc?: (string | number)[]; msg?: string }[] | string;

/**
 * Saves a workflow: name, switch and its REActions, which replace all the saved ones.
 * Throws only when the server can't be reached.
 */
export async function saveWorkflow(
  id: number,
  update: { name: string; enable: boolean; reactions: ReactionNode[] },
): Promise<SaveResult> {
  const { data, error, response } = await client.PUT("/workflows/{workflow_id}", {
    params: { path: { workflow_id: id } },
    body: update,
  });
  if (data) return { ok: true, workflow: data };
  const detail = (error as { detail?: ErrorDetail } | undefined)?.detail;
  const first = Array.isArray(detail) ? detail[0] : undefined;
  const step = first?.loc?.[1] === "reactions" && typeof first.loc[2] === "number" ? first.loc[2] : undefined;
  return { ok: false, status: response.status, message: first?.msg, step };
}
