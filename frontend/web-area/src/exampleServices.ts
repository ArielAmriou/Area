// Example data for the services page while the server has no services API.
// Remove it once the list comes from the server through the generated client.
import type { FlowStep } from "./Components/automations/ServiceFlow";

/**
 * connected: account linked and working. expired: linked, but the link must be renewed.
 * disconnected: not linked yet. builtIn: nothing to link (the timer).
 */
export type ServiceState = "connected" | "expired" | "disconnected" | "builtIn";

export type Service = {
  id: string;
  name: string;
  tile: FlowStep;
  state: ServiceState;
};

export const exampleServices: Service[] = [
  { id: "gmail", name: "Gmail", tile: "G", state: "connected" },
  { id: "google-drive", name: "Google Drive", tile: "GD", state: "expired" },
  { id: "discord", name: "Discord", tile: "D", state: "disconnected" },
  { id: "telegram", name: "Telegram", tile: "T", state: "disconnected" },
  { id: "timer", name: "Timer", tile: { kind: "timer" }, state: "builtIn" },
];

/** Warning shown at the top of the page, such as an expired link that paused an automation. */
export const exampleServicesWarning =
  "The Google Drive connection has expired. “Invoice archive” is paused.";
