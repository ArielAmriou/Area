import { client, getApiUrl } from "./client";
import type { components } from "./schema";

export type Workflow = components["schemas"]["WorkflowRead"];

/**
 * The workflows of the signed-in account, or the HTTP status when the server refuses
 * (401: the token is no longer valid). Throws when the server can't be reached.
 */
export async function listWorkflows(): Promise<Workflow[] | { status: number }> {
  const { data, response } = await client.GET("/workflows/", { baseUrl: getApiUrl() });
  return data ?? { status: response.status };
}

/**
 * Turns a workflow on or off, keeping its trigger and its steps. Answers true on success, false
 * when the server refuses or can't be reached.
 */
export async function setWorkflowOn(id: number, enable: boolean): Promise<boolean> {
  try {
    const { response } = await client.PATCH("/workflows/{workflow_id}", {
      baseUrl: getApiUrl(),
      params: { path: { workflow_id: id } },
      body: { enable },
    });
    return response.ok;
  } catch {
    return false;
  }
}
