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
import { Tile, type FlowStep } from "../automations/ServiceFlow";
import Icon from "../ui/Icon";

// Fixed sizes, so the steps can be stacked without waiting for React Flow to measure them.
const STEP_WIDTH = 400;
const STEP_HEIGHT = 80;
const ADD_SIZE = 48;
const GAP = 24;

type StepData = {
  /** "When" for the trigger, "Then" for a REAction. */
  kind: string;
  number: number;
  title: string;
  /** Absent: nothing chosen yet, a dashed tile. */
  tile?: FlowStep;
  isSelected: boolean;
  error?: string;
};

/** `index`: where the new step goes in the list of REActions. */
type AddData = { label: string; index: number };

type StepNode = Node<StepData, "step">;
type AddNode = Node<AddData, "add">;

// The edges need handles; the design shows plain lines, so the handles are hidden.
const hiddenHandle = "!size-0 !min-h-0 !min-w-0 !border-0 !bg-transparent";

function StepNodeView({ data }: NodeProps<StepNode>) {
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
            <b className="font-bold text-foreground">{kind}</b> · step {number}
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
        data-tip="Add a step"
        type="button"
      >
        <Icon small name="plus" />
      </button>
      <Handle className={hiddenHandle} isConnectable={false} position={Position.Bottom} type="source" />
    </>
  );
}

const nodeTypes = { step: StepNodeView, add: AddNodeView } satisfies NodeTypes;

export type CanvasStep = Omit<StepData, "kind" | "number" | "isSelected"> & { id: string };

type BuilderCanvasProps = {
  trigger: CanvasStep;
  steps: CanvasStep[];
  selectedId: string | null;
  onSelect: (id: string) => void;
  /** Adds a step at this position in `steps`. */
  onAdd: (index: number) => void;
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

/**
 * The steps of an automation, top to bottom, drawn with React Flow: the trigger, then the
 * REActions, with a "+" between them to add one. The graph is computed from the steps:
 * nothing is dragged or connected by hand.
 */
function BuilderCanvas({ trigger, steps, selectedId, onSelect, onAdd }: BuilderCanvasProps) {
  const { ref, width } = useWidth();
  const nodes: (StepNode | AddNode)[] = [];
  const edges: Edge[] = [];
  let y = 0;

  const pushStep = (step: CanvasStep, kind: string, number: number) => {
    nodes.push({
      id: step.id,
      type: "step",
      position: { x: -STEP_WIDTH / 2, y },
      style: { width: STEP_WIDTH },
      data: {
        ...step,
        kind,
        number,
        isSelected: selectedId === step.id,
      },
    });
    y += STEP_HEIGHT + GAP;
  };
  const pushAdd = (index: number, afterNumber: number) => {
    nodes.push({
      id: `add-${index}`,
      type: "add",
      position: { x: -ADD_SIZE / 2, y },
      // Above the steps, so its hint bubble is not hidden by the next step.
      zIndex: 1,
      data: { label: `Add a step after step ${afterNumber}`, index },
    });
    y += ADD_SIZE + GAP;
  };

  pushStep(trigger, "When", 1);
  pushAdd(0, 1);
  steps.forEach((step, i) => {
    pushStep(step, "Then", i + 2);
    pushAdd(i + 1, i + 2);
  });
  for (let i = 1; i < nodes.length; i++) {
    edges.push({
      id: `${nodes[i - 1].id}-${nodes[i].id}`,
      source: nodes[i - 1].id,
      target: nodes[i].id,
      type: "straight",
      style: { stroke: "var(--edge)", strokeWidth: 2 },
    });
  }

  return (
    <section ref={ref} aria-label="Steps, top to bottom" className="w-full" style={{ height: y + GAP }}>
      <ReactFlow
        edges={edges}
        edgesFocusable={false}
        elementsSelectable={false}
        maxZoom={1}
        minZoom={1}
        nodeTypes={nodeTypes}
        nodes={nodes}
        nodesConnectable={false}
        nodesDraggable={false}
        nodesFocusable={false}
        // The buttons of the nodes have no handler of their own: their click (mouse or keyboard)
        // reaches the node. Without a click handler, React Flow also ignores the pointer on nodes.
        onNodeClick={(_, node) => (node.type === "add" ? onAdd(node.data.index) : onSelect(node.id))}
        panOnDrag={false}
        preventScrolling={false}
        // The nodes are placed around x = 0: the middle of the canvas, with a margin on top.
        viewport={{ x: width / 2, y: GAP, zoom: 1 }}
        // React Flow follows the system dark mode; the page's own colors show through instead.
        style={{ backgroundColor: "transparent" }}
        zoomOnDoubleClick={false}
        zoomOnPinch={false}
        zoomOnScroll={false}
      >
      </ReactFlow>
    </section>
  );
}

export default BuilderCanvas;
