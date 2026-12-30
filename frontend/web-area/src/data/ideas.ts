// Ideas shown to an account with no automation yet, in the language of the texts.
import type { TFunction } from "i18next";
import type { Idea } from "../api/automations";

export function ideasFor(t: TFunction): Idea[] {
  return [
    { id: "school-mail", title: t("ideas.schoolMail"), steps: ["G", "T"] },
    { id: "drive-invoices", title: t("ideas.driveInvoices"), steps: ["G", "GD"] },
    { id: "morning", title: t("ideas.morning"), steps: [{ kind: "timer" }, "T"] },
  ];
}
