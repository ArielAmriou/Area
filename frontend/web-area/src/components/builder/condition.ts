import type { Step } from "./StepPanel";

/**
 * The condition step (`logic.if`). Its branches depend on its settings (ADR-0016): `true` (the
 * `if`), one `else_if_<n>` per item of `else_ifs`, then `false` (the `else`). The catalogue only
 * gives those of a condition with no `else if`, so the builder reads the rest from the settings.
 */
const CONDITION = "logic.if";
const ELSE_IF = "else_if_";

function elseIfs(step: Step): unknown[] {
  const value = step.params.else_ifs;
  return Array.isArray(value) ? value : [];
}

/** The branches of `step`: those of the catalogue (`branches`), or those of a condition. */
export function stepBranches(step: Step, branches: string[]): string[] {
  if (step.type !== CONDITION) return branches;
  return ["true", ...elseIfs(step).map((_, i) => `${ELSE_IF}${i + 1}`), "false"];
}

/** The n of an `else_if_<n>` branch, nothing for another branch. */
export function elseIfNumber(branch: string): number | undefined {
  const match = new RegExp(`^${ELSE_IF}(\\d+)$`).exec(branch);
  return match ? Number(match[1]) : undefined;
}

/**
 * When an `else if` is removed from a condition, the ones after it move up: `else_if_3` becomes
 * `else_if_2`. The steps below them must follow. Gives the old branch -> the new one, `null` for
 * the removed branch (its steps move to the first branch), or nothing if no `else if` was removed.
 *
 * The removed item is the first one that is no longer at its place: the settings form keeps the
 * other items as they were.
 */
export function branchRenames(before: Step, after: Step): Map<string, string | null> {
  const renames = new Map<string, string | null>();
  if (before.type !== CONDITION || after.type !== CONDITION) return renames;
  const old = elseIfs(before);
  const next = elseIfs(after);
  if (next.length !== old.length - 1) return renames;
  let removed = old.findIndex((item, i) => item !== next[i]);
  if (removed === -1) removed = old.length - 1;
  renames.set(`${ELSE_IF}${removed + 1}`, null);
  for (let i = removed + 1; i < old.length; i++) renames.set(`${ELSE_IF}${i + 1}`, `${ELSE_IF}${i}`);
  return renames;
}
