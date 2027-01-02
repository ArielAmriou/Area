import { useEffect, useRef, useState } from "react";
import {
  Handle,
  Position,
  ReactFlow,
  type Edge,
  type Node,
  type NodeProps,
  type NodeTypes,
} from "@xyflow/react";
import type { TFunction } from "i18next";
import { useTranslation } from "react-i18next";
import { Tile, type FlowStep } from "../automations/ServiceFlow";
import Icon from "../ui/Icon";
import { elseIfNumber } from "./condition";
import { OUT, TRIGGER, childrenOf, type TreeEdge } from "./tree";

// Fixed sizes, so the tree can be laid out without waiting for React Flow to measure it.
const STEP_WIDTH = 360;
const STEP_HEIGHT = 80;
const ADD_SIZE = 48;
const GAP = 24;

type StepData = {
  /** "When" for the trigger, "Then" for a REAction. */
  kind: "When" | "Then";
  number: number;
  title: string;
  /** Absent: nothing chosen yet, a dashed tile. */
  tile?: FlowStep;
  isSelected: boolean;
  error?: string;
};

/** A button under a branch: `insert` adds a step right there, `parallel` one next to those below. */
type AddData = { label: string; tip: string; source: string; branch: string; action: "insert" | "parallel" };

type StepNode = Node<StepData, "step">;
type AddNode = Node<AddData, "add">;

// The edges need handles; the design shows plain lines, so the handles are hidden.
const hiddenHandle = "!size-0 !min-h-0 !min-w-0 !border-0 !bg-transparent";

function StepNodeView({ data }: NodeProps<StepNode>) {
  const { t } = useTranslation();
  const { kind, number, title, tile, isSelected, error } = data;
  const errorId = `step-${number}-error`;
  return (
    <>
      <Handle className={hiddenHandle} isConnectable={false} position={Position.Top} type="target" />
      <button
        aria-describedby={error ? errorId : undefined}
        aria-pressed={isSelected}
        className={`nodrag nopan flex w-full cursor-pointer items-center gap-3.5 rounded-[16px] border-2 bg-surface p-[14px] text-left text-foreground ${
          error
            ? "border-danger shadow-[5px_5px_0_var(--danger-soft)]"
            : isSelected
              ? "border-edge shadow-[5px_5px_0_var(--brand)]"
              : "border-edge shadow-edge-sm hover:bg-sunken"
        }`}
        style={{ height: STEP_HEIGHT }}
        type="button"
      >
        {tile ? (
          <Tile step={tile} />
        ) : (
          <span className="grid size-9 shrink-0 place-items-center rounded-[6px] border-[1.5px] border-dashed border-stroke font-bold text-muted">
            ?
          </span>
        )}
        <span className="flex min-w-0 grow flex-col">
          <span className="text-[13px] leading-4.5 font-semibold text-muted">
            <b className="font-bold text-foreground">{kind === "When" ? t("step.when") : t("step.then")}</b> ·{" "}
            {t("step.number", { number })}
          </span>
          <span className="truncate text-[15px] leading-5.5 font-semibold">{title}</span>
          {error && (
            <span className="truncate text-sm font-semibold text-danger" id={errorId}>
              {error}
            </span>
          )}
        </span>
      </button>
      <Handle className={hiddenHandle} isConnectable={false} position={Position.Bottom} type="source" />
    </>
  );
}

function AddNodeView({ data }: NodeProps<AddNode>) {
  return (
    <>
      <Handle className={hiddenHandle} isConnectable={false} position={Position.Top} type="target" />
      <button
        aria-label={data.label}
        className="nodrag nopan grid size-12 cursor-pointer place-items-center rounded-full border-2 border-edge bg-surface text-foreground hover:bg-sunken"
        data-tip={data.tip}
        type="button"
      >
        <Icon small name={data.action === "insert" ? "plus" : "split"} />
      </button>
      <Handle className={hiddenHandle} isConnectable={false} position={Position.Bottom} type="source" />
    </>
  );
}

const nodeTypes = { step: StepNodeView, add: AddNodeView } satisfies NodeTypes;

export type CanvasStep = Omit<StepData, "kind" | "number" | "isSelected"> & {
  id: string;
  /** The outputs the next steps can hang from: `["out"]` for most, `["true"]` for a condition. */
  branches: string[];
};

type BuilderCanvasProps = {
  trigger: CanvasStep;
  steps: CanvasStep[];
  edges: TreeEdge[];
  /** The number shown on each step, by id. */
  numbers: Map<string, number>;
  selectedId: string | null;
  onSelect: (id: string) => void;
  /** Adds a step right after this branch of `source`: the steps below move under it. */
  onInsert: (source: string, branch: string) => void;
  /** Adds a step on this branch of `source`, next to the steps already there. */
  onAddParallel: (source: string, branch: string) => void;
};

/** Width of an element, kept up to date when it is resized. */
function useWidth() {
  const ref = useRef<HTMLElement>(null);
  const [width, setWidth] = useState(0);
  useEffect(() => {
    const element = ref.current;
    if (!element) return;
    const observer = new ResizeObserver(([entry]) => setWidth(entry.contentRect.width));
    observer.observe(element);
    return () => observer.disconnect();
  }, []);
  return { ref, width };
}

/** What a branch is called next to its line. Nothing for the single output of most steps. */
function branchLabel(branch: string, t: TFunction): string | undefined {
  if (branch === OUT) return undefined;
  if (branch === "true") return t("canvas.ifTrue");
  if (branch === "false") return t("canvas.else");
  const elseIf = elseIfNumber(branch);
  if (elseIf !== undefined) return t("canvas.elseIf", { number: elseIf });
  return branch;
}

const edgeStyle = { stroke: "var(--edge)", strokeWidth: 2 };

/**
 * The steps of an automation as a tree, top to bottom, drawn with React Flow: the trigger, then
 * the REActions hanging from it. Under each branch of a step, a "+" adds a step right there, and,
 * when steps already hang from it, a second button adds one next to them (they run side by side).
 * The layout is computed from the tree: nothing is dragged or connected by hand.
 */
function BuilderCanvas(props: BuilderCanvasProps) {
  const { trigger, steps, edges, numbers, selectedId, onSelect, onInsert, onAddParallel } = props;
  const { t } = useTranslation();
  const { ref, width } = useWidth();
  const byId = new Map([trigger, ...steps].map((step) => [step.id, step]));

  // Width of the subtree of each step: its own box, or its branches side by side if wider.
  const widths = new Map<string, number>();
  const branchWidth = (id: string, branch: string): number => {
    const children = childrenOf(edges, id, branch);
    if (children.length === 0) return ADD_SIZE;
    return children.reduce((sum, child) => sum + subtreeWidth(child), 0) + GAP * (children.length - 1);
  };
  const subtreeWidth = (id: string): number => {
    const known = widths.get(id);
    if (known !== undefined) return known;
    const branches = byId.get(id)?.branches ?? [OUT];
    const below = branches.reduce((sum, branch) => sum + branchWidth(id, branch), 0) + GAP * (branches.length - 1);
    const result = Math.max(STEP_WIDTH, below);
    widths.set(id, result);
    return result;
  };

  const nodes: (StepNode | AddNode)[] = [];
  const lines: Edge[] = [];
  let height = 0;

  const placeStep = (id: string, left: number, y: number) => {
    const step = byId.get(id);
    if (!step) return;
    const center = left + subtreeWidth(id) / 2;
    const isTrigger = id === TRIGGER;
    nodes.push({
      id,
      type: "step",
      position: { x: center - STEP_WIDTH / 2, y },
      style: { width: STEP_WIDTH },
      data: {
        title: step.title,
        tile: step.tile,
        error: step.error,
        kind: isTrigger ? "When" : "Then",
        number: isTrigger ? 1 : (numbers.get(id) ?? 0),
        isSelected: selectedId === id,
      },
    });
    const addY = y + STEP_HEIGHT + GAP;
    const childY = addY + ADD_SIZE + GAP;
    height = Math.max(height, addY + ADD_SIZE);

    const branchWidths = step.branches.map((branch) => branchWidth(id, branch));
    const total = branchWidths.reduce((sum, w) => sum + w, 0) + GAP * (step.branches.length - 1);
    let branchLeft = center - total / 2;
    step.branches.forEach((branch, i) => {
      const branchCenter = branchLeft + branchWidths[i] / 2;
      const children = childrenOf(edges, id, branch);
      const number = isTrigger ? 1 : (numbers.get(id) ?? 0);
      const label = branchLabel(branch, t);
      const addId = `add-${id}-${branch}`;
      nodes.push({
        id: addId,
        type: "add",
        position: { x: branchCenter - ADD_SIZE / 2, y: addY },
        // Above the steps, so its hint bubble is not hidden by the next step.
        zIndex: 1,
        data: {
          label: label ? t("canvas.addOn", { branch: label, number }) : t("canvas.addAfter", { number }),
          tip: t("canvas.addTip"),
          source: id,
          branch,
          action: "insert",
        },
      });
      lines.push({ id: `${id}-${addId}`, source: id, target: addId, type: "smoothstep", style: edgeStyle, label });
      if (children.length > 0) {
        nodes.push({
          id: `parallel-${id}-${branch}`,
          type: "add",
          position: { x: branchCenter + ADD_SIZE / 2 + GAP / 2, y: addY },
          zIndex: 1,
          data: {
            label: label ? t("canvas.addNextOn", { branch: label, number }) : t("canvas.addNextAfter", { number }),
            tip: t("canvas.addNextTip"),
            source: id,
            branch,
            action: "parallel",
          },
        });
      }
      let childLeft = branchCenter - branchWidths[i] / 2;
      for (const child of children) {
        lines.push({ id: `${addId}-${child}`, source: addId, target: child, type: "smoothstep", style: edgeStyle });
        placeStep(child, childLeft, childY);
        childLeft += subtreeWidth(child) + GAP;
      }
      branchLeft += branchWidths[i] + GAP;
    });
  };

  const treeWidth = subtreeWidth(TRIGGER);
  placeStep(TRIGGER, 0, 0);
  // Smaller when the tree is wider than the page, so every step stays in view.
  const zoom = width > 0 ? Math.min(1, width / (treeWidth + 2 * GAP)) : 1;

  return (
    <section
      ref={ref}
      aria-label={t("canvas.label")}
      className="w-full"
      style={{ height: (height + GAP) * zoom + GAP }}
    >
      <ReactFlow
        edges={lines}
        edgesFocusable={false}
        elementsSelectable={false}
        maxZoom={1}
        minZoom={0.1}
        nodeTypes={nodeTypes}
        nodes={nodes}
        nodesConnectable={false}
        nodesDraggable={false}
        nodesFocusable={false}
        // The buttons of the nodes have no handler of their own: their click (mouse or keyboard)
        // reaches the node. Without a click handler, React Flow also ignores the pointer on nodes.
        onNodeClick={(_, node) => {
          if (node.type !== "add") return onSelect(node.id);
          const { source, branch, action } = node.data as AddData;
          (action === "insert" ? onInsert : onAddParallel)(source, branch);
        }}
        panOnDrag={false}
        preventScrolling={false}
        // The tree is placed from x = 0: centered in the canvas, with a margin on top.
        viewport={{ x: (width - treeWidth * zoom) / 2, y: GAP, zoom }}
        // React Flow follows the system dark mode; the page's own colors show through instead.
        style={{ backgroundColor: "transparent" }}
        zoomOnDoubleClick={false}
        zoomOnPinch={false}
        zoomOnScroll={false}
      ></ReactFlow>
    </section>
  );
}

export default BuilderCanvas;
