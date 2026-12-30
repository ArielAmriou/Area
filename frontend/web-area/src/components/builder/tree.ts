import type { Step } from "./StepPanel";

/** The `source` of an edge that starts at the trigger. */
export const TRIGGER = "trigger";
/** The branch of a step with a single output. */
export const OUT = "out";

export type TreeEdge = { source: string; target: string; branch: string };

/**
 * The steps of an automation and the links between them, as the server saves them: every step
 * hangs from the trigger or from another step, on one of its branches.
 */
export type Tree = { steps: Step[]; edges: TreeEdge[] };

/** A new step id, `n1`, `n2`…: short, so it is easy to write in `{{nodes.n2.name}}`. */
export function newStepId(steps: Step[]): string {
  const used = steps.map((step) => /^n(\d+)$/.exec(step.id)).map((match) => (match ? Number(match[1]) : 0));
  return `n${Math.max(0, ...used) + 1}`;
}

/** The ids of the steps hanging from this branch of `source`, in order. */
export function childrenOf(edges: TreeEdge[], source: string, branch: string): string[] {
  return edges.filter((edge) => edge.source === source && edge.branch === branch).map((edge) => edge.target);
}

/** Adds `step` right after this branch of `source`: the steps that hung there now hang from it. */
export function insertStep(tree: Tree, source: string, branch: string, step: Step): Tree {
  const edges = tree.edges.map((edge) =>
    edge.source === source && edge.branch === branch ? { ...edge, source: step.id, branch: OUT } : edge,
  );
  return { steps: [...tree.steps, step], edges: [...edges, { source, target: step.id, branch }] };
}

/** Adds `step` on this branch of `source`, next to the steps already there: they run side by side. */
export function addParallelStep(tree: Tree, source: string, branch: string, step: Step): Tree {
  return { steps: [...tree.steps, step], edges: [...tree.edges, { source, target: step.id, branch }] };
}

/** Removes the step: the steps that hung from it now hang where it hung. */
export function deleteStep(tree: Tree, id: string): Tree {
  const parent = tree.edges.find((edge) => edge.target === id);
  const edges = tree.edges
    .filter((edge) => edge.target !== id)
    .map((edge) =>
      edge.source === id && parent ? { ...edge, source: parent.source, branch: parent.branch } : edge,
    );
  return { steps: tree.steps.filter((step) => step.id !== id), edges };
}

/**
 * Replaces a step. The steps hanging from a branch in `renames` move to its new name, or to the
 * first branch for `null`. Then, if the step has other branches (`branches`), the steps that hung
 * from a branch it no longer has move to its first one.
 */
export function updateStep(
  tree: Tree,
  step: Step,
  branches: string[],
  renames: Map<string, string | null> = new Map(),
): Tree {
  const first = branches[0] ?? OUT;
  const edges = tree.edges.map((edge) => {
    if (edge.source !== step.id) return edge;
    const renamed = renames.has(edge.branch) ? (renames.get(edge.branch) ?? first) : edge.branch;
    const branch = branches.includes(renamed) ? renamed : first;
    return branch === edge.branch ? edge : { ...edge, branch };
  });
  return { steps: tree.steps.map((s) => (s.id === step.id ? step : s)), edges };
}

/** The step ids from top to bottom, branch by branch: the order of their numbers. */
export function stepOrder(edges: TreeEdge[]): string[] {
  const order: string[] = [];
  const visit = (source: string) => {
    for (const edge of edges) {
      if (edge.source === source && !order.includes(edge.target)) {
        order.push(edge.target);
        visit(edge.target);
      }
    }
  };
  visit(TRIGGER);
  return order;
}
