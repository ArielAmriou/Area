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
 * Turns a workflow on or off. The server only changes the switch along with the REActions, so the
 * saved ones are read first and sent back as they are; the trigger is left out, so it is kept.
 * Answers true on success, false when the server refuses or can't be reached.
 */
export async function setWorkflowOn(id: number, enable: boolean): Promise<boolean> {
  try {
    const params = { path: { workflow_id: id } };
    const { data: workflow } = await client.GET("/workflows/{workflow_id}", { baseUrl: getApiUrl(), params });
    if (!workflow) return false;
    const { response } = await client.PUT("/workflows/{workflow_id}", {
      baseUrl: getApiUrl(),
      params,
      body: { name: workflow.name, enable, reactions: workflow.reactions },
    });
    return response.ok;
  } catch {
    return false;
  }
}
