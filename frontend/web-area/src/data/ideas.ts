// Ideas shown to an account with no automation yet.
import type { Idea } from "../api/automations";

export const ideas: Idea[] = [
  { id: "school-mail", title: "School emails on Telegram", steps: ["G", "T"] },
  { id: "drive-invoices", title: "File invoices in Drive", steps: ["G", "GD"] },
  { id: "morning", title: "A reminder every morning", steps: [{ kind: "timer" }, "T"] },
];
