// Example data for the home page while the server has no automations API.
// Remove it once the list comes from the server through the generated client.
import type { FlowStep } from "./Components/automations/ServiceFlow";

export type AutomationStatus = "failed" | "retrying" | "succeeded" | "scheduled";

export type Automation = {
  id: string;
  name: string;
  steps: FlowStep[];
  isOn: boolean;
  status: AutomationStatus;
  /** Status label, such as "Retrying (2 of 3)". */
  statusLabel: string;
  /** Text after the status, such as "12 min ago". */
  detail: string;
  /** Text after "Off" when the automation is turned off. */
  offDetail?: string;
};

export type Idea = { id: string; title: string; steps: FlowStep[] };

export const exampleAutomations: Automation[] = [
  {
    id: "telegram-discord",
    name: "Telegram → Discord bridge",
    steps: ["T", "D"],
    isOn: true,
    status: "failed",
    statusLabel: "Failed",
    detail: "12 min ago",
  },
  {
    id: "invoices",
    name: "Invoice archive",
    steps: ["G", "GD", "T"],
    isOn: true,
    status: "retrying",
    statusLabel: "Retrying (2 of 3)",
    detail: "Google Drive is slow",
  },
  {
    id: "mail-alert",
    name: "Email alert",
    steps: ["G", { kind: "ai" }, "T"],
    isOn: true,
    status: "succeeded",
    statusLabel: "Succeeded",
    detail: "5 min ago",
  },
  {
    id: "morning-reminder",
    name: "Morning reminder",
    steps: [{ kind: "timer" }, "T"],
    isOn: false,
    status: "scheduled",
    statusLabel: "Scheduled",
    detail: "tomorrow at 7:30 AM",
    offDetail: "every day at 7:30 AM",
  },
];

export const ideas: Idea[] = [
  { id: "school-mail", title: "School emails on Telegram", steps: ["G", "T"] },
  { id: "drive-invoices", title: "File invoices in Drive", steps: ["G", "GD"] },
  { id: "morning", title: "A reminder every morning", steps: [{ kind: "timer" }, "T"] },
];
