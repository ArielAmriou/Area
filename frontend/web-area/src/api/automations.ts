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

/** HTTP status of the answer: 201 on success. Throws only when the server can't be reached. */
export async function createWorkflow(name: string): Promise<number> {
  const { response } = await client.POST("/workflows/", { body: { name } });
  return response.status;
}
