import { client } from "./client";
import type { FlowStep } from "../components/automations/ServiceFlow";
import type { components } from "./schema";

type ServiceEntry = components["schemas"]["ServiceEntry"];

/**
 * connected: account linked and working. expired: linked, but the link must be renewed.
 * disconnected: not linked yet. builtIn: nothing to link.
 */
export type ServiceState = "connected" | "expired" | "disconnected" | "builtIn";

export type Service = {
  id: string;
  name: string;
  tile: FlowStep;
  state: ServiceState;
  actionCount: number;
  reactionCount: number;
};

/** Display name and tile of the services the server knows; others get a capitalized name and initial. */
const known: Record<string, { name: string; tile: FlowStep }> = {
  ai: { name: "AI", tile: { kind: "ai" } },
  discord: { name: "Discord", tile: "D" },
  gmail: { name: "Gmail", tile: "G" },
  google_drive: { name: "Google Drive", tile: "GD" },
  telegram: { name: "Telegram", tile: "T" },
  timer: { name: "Timer", tile: { kind: "timer" } },
};

/** Display name and tile of a service, from its key in the server ("discord", "google_drive"). */
export function serviceLook(key: string): { name: string; tile: FlowStep } {
  const fallbackName = key.charAt(0).toUpperCase() + key.slice(1).replace(/_/g, " ");
  return known[key] ?? { name: fallbackName, tile: fallbackName.charAt(0) };
}

function toService(entry: ServiceEntry): Service {
  const { name, tile } = serviceLook(entry.name);
  return {
    id: entry.name,
    name,
    tile,
    // The server has no account linking yet: every service it lists works without one.
    state: "builtIn",
    actionCount: entry.actions.length,
    reactionCount: entry.reactions.length,
  };
}

/** The services of the server, from its public /about.json, or null if it can't be reached. */
export async function listServices(): Promise<Service[] | null> {
  try {
    const { data } = await client.GET("/about.json");
    return data ? data.services.map(toService) : null;
  } catch {
    return null;
  }
}
