// The logic of the AI node's settings that needs no component.
import { TRIGGER, type Tree } from "./tree";

/** The REAction shown as the "AI node". */
export const AI_REACTION = "ai.generate_text";

/** The fields of a timer event, see the server's `check_timer`. */
const TIMER_FIELDS = ["date", "hour", "minute", "weekday", "fired_at"] as const;

/** The fields each REAction gives to the steps below it. Discord gives none. */
const OUTPUT_FIELDS: Record<string, readonly ("text" | "message_id")[]> = {
  [AI_REACTION]: ["text"],
  "telegram.send_message": ["message_id"],
};

export type PlaceholderOption = {
  /** The text written in the field, such as `{{nodes.n1.text}}`. */
  token: string;
  /** The value it stands for: one field, or `all` for the whole output. */
  field: "all" | "text" | "message_id" | (typeof TIMER_FIELDS)[number];
  /** The number of the step it comes from; 1 is the trigger. */
  step: number;
};

/**
 * The placeholders that give a value when the step `stepId` runs (ADR-0011, ADR-0015): the output
 * of the step just above, those of the steps higher up, then what the timer gives. A field names
 * its step (`nodes.<id>`), so it keeps its meaning when a step is inserted or deleted in between.
 */
export function placeholderOptions(
  tree: Tree,
  stepId: string,
  triggerType: string,
  numbers: Map<string, number>,
): PlaceholderOption[] {
  const parentOf = (id: string) => tree.edges.find((edge) => edge.target === id)?.source;
  const typeOf = (id: string) => tree.steps.find((step) => step.id === id)?.type ?? "";

  // A condition passes on what it got: the values are then those of a step higher up.
  let source = parentOf(stepId);
  while (source && source !== TRIGGER && typeOf(source) === "logic.if") source = parentOf(source);

  const options: PlaceholderOption[] = [];
  for (let id = source; id && id !== TRIGGER; id = parentOf(id)) {
    const step = numbers.get(id) ?? 0;
    const fields = OUTPUT_FIELDS[typeOf(id)] ?? [];
    for (const field of fields) options.push({ token: `{{nodes.${id}.${field}}}`, field, step });
    // The whole output can only be named for the step just above.
    if (id === source && fields.length > 0) options.push({ token: "{{previous_node}}", field: "all", step });
  }
  if (triggerType.startsWith("timer.")) {
    for (const field of TIMER_FIELDS) options.push({ token: `{{trigger.${field}}}`, field, step: 1 });
  }
  return options;
}

/**
 * `text` with `token` in place of the selection `start`-`end`, and where the caret goes after it.
 * Null when the result would be longer than `maxLength`.
 */
export function insertAt(
  text: string,
  token: string,
  start: number,
  end: number,
  maxLength: number,
): { text: string; caret: number } | null {
  const next = text.slice(0, start) + token + text.slice(end);
  return next.length > maxLength ? null : { text: next, caret: start + token.length };
}

/**
 * The models to offer. A saved model the provider no longer lists is kept, first, so the settings
 * never lose it silently.
 */
export function modelOptions(models: string[], saved: string | undefined): string[] {
  return saved && !models.includes(saved) ? [saved, ...models] : models;
}
