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
  /** When it was last changed (ISO date): the row shows "updated 3 days ago". */
  updatedAt: string;
  /** Text after "Off" when the automation is turned off. */
  offDetail?: string;
};

export type Idea = { id: string; title: string; steps: FlowStep[] };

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
    updatedAt: workflow.updated_at,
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
 * The workflow `id` of the signed-in account, with its trigger and its tree of steps (nodes and
 * edges): undefined if it has none with this id, null if the server can't be reached.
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
export type GraphNode = components["schemas"]["GraphNode"];
export type GraphEdge = components["schemas"]["GraphEdge"];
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

/** What the server refused, when it says: the trigger, a node or an edge, by index. */
export type RefusedPart = { kind: "action" } | { kind: "nodes" | "edges"; index: number };

export type SaveResult =
  | { ok: true; workflow: WorkflowFull }
  | { ok: false; status: number; message?: string; part?: RefusedPart };

type ErrorDetail = { loc?: (string | number)[]; msg?: string }[] | string;

/** Which part of the body the server refused, from the `loc` of its error. */
function refusedPart(loc: (string | number)[] | undefined): RefusedPart | undefined {
  if (loc?.[1] === "action") return { kind: "action" };
  if ((loc?.[1] === "nodes" || loc?.[1] === "edges") && typeof loc[2] === "number") {
    return { kind: loc[1], index: loc[2] };
  }
  return undefined;
}

/**
 * Saves a workflow: name, switch, trigger and its steps, whose nodes and edges replace all the
 * saved ones. `action`: null removes the trigger, absent keeps the saved one. Throws only when the
 * server can't be reached.
 */
export async function saveWorkflow(
  id: number,
  update: {
    name: string;
    enable: boolean;
    action?: ActionNode | null;
    nodes: GraphNode[];
    edges: GraphEdge[];
  },
): Promise<SaveResult> {
  const { data, error, response } = await client.PUT("/workflows/{workflow_id}", {
    params: { path: { workflow_id: id } },
    body: update,
  });
  if (data) return { ok: true, workflow: data };
  const detail = (error as { detail?: ErrorDetail } | undefined)?.detail;
  const first = Array.isArray(detail) ? detail[0] : undefined;
  return { ok: false, status: response.status, message: first?.msg, part: refusedPart(first?.loc) };
}

/** Turns a workflow on or off, keeping its trigger and its steps. Answers true on success. */
export async function setWorkflowOn(id: number, enable: boolean): Promise<boolean> {
  try {
    const { data } = await client.PATCH("/workflows/{workflow_id}", {
      params: { path: { workflow_id: id } },
      body: { enable },
    });
    return data !== undefined;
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

export type Run = components["schemas"]["RunRead"];
export type RunDetail = components["schemas"]["RunDetail"];

/** The latest runs of a workflow, newest first, or null if they can't be loaded. */
export async function listRuns(id: number): Promise<Run[] | null> {
  try {
    const { data } = await client.GET("/workflows/{workflow_id}/runs", {
      // The most the server gives: none is missed after the tab stayed hidden for a while.
      params: { path: { workflow_id: id }, query: { limit: 100 } },
    });
    return data ?? null;
  } catch {
    return null;
  }
}

/** One run of a workflow with its steps, or null if it can't be loaded. */
export async function getRun(workflowId: number, runId: number): Promise<RunDetail | null> {
  try {
    const { data } = await client.GET("/workflows/{workflow_id}/runs/{run_id}", {
      params: { path: { workflow_id: workflowId, run_id: runId } },
    });
    return data ?? null;
  } catch {
    return null;
  }
}
