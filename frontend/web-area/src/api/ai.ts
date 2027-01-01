import { client } from "./client";
import type { components } from "./schema";

export type AIProvider = components["schemas"]["ProviderItem"];

/** The AI providers of the server, or null if they can't be loaded. */
export async function listProviders(): Promise<AIProvider[] | null> {
  try {
    const { data } = await client.GET("/ai/providers");
    return data ?? null;
  } catch {
    return null;
  }
}

/** `status` is the HTTP status of a refusal, null when the server can't be reached. */
export type AIModel = components["schemas"]["ModelItem"];
export type ModelsResult = { ok: true; models: AIModel[] } | { ok: false; status: number | null };

/** The models of `provider` that can answer a prompt. */
export async function listModels(provider: string): Promise<ModelsResult> {
  try {
    const { data, response } = await client.GET("/ai/providers/{provider}/models", {
      params: { path: { provider } },
    });
    return data ? { ok: true, models: data } : { ok: false, status: response.status };
  } catch {
    return { ok: false, status: null };
  }
}
