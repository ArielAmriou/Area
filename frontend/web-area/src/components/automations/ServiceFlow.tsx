import Icon from "../ui/Icon";

/** A service in a flow: its short name ("G", "GD"), or a timer or AI step. */
export type FlowStep = string | { kind: "timer" | "ai" };

function Tile({ step, large = false }: { step: FlowStep; large?: boolean }) {
  const isAi = typeof step !== "string" && step.kind === "ai";
  const size = large ? "size-12 rounded-[10px] text-[17px]" : "size-9 rounded-[6px] text-sm";
  const text = typeof step === "string" && step.length > 1 ? "text-xs" : "";
  return (
    <span
      className={`grid shrink-0 place-items-center border-2 border-edge font-bold leading-none tracking-tight ${size} ${text} ${
        isAi ? "bg-brand text-brand-foreground" : "bg-surface text-foreground"
      }`}
    >
      {typeof step === "string" ? step : <Icon small name={step.kind === "ai" ? "sparkle" : "timer"} />}
    </span>
  );
}

/**
 * The services an automation chains, left to right.
 * "stacked" overlaps the tiles (list rows); otherwise they are joined by arrows (idea cards).
 */
function ServiceFlow({ steps, stacked = false }: { steps: FlowStep[]; stacked?: boolean }) {
  return (
    <span aria-hidden="true" className={`flex shrink-0 items-center ${stacked ? "w-24 -space-x-2" : ""}`}>
      {steps.map((step, i) => (
        <span key={i} className="flex items-center">
          {!stacked && i > 0 && (
            <span className="relative mr-1 h-0.5 w-5.5 bg-edge after:absolute after:-top-1.25 after:-right-0.5 after:border-y-6 after:border-l-8 after:border-y-transparent after:border-l-edge" />
          )}
          <Tile step={step} />
        </span>
      ))}
    </span>
  );
}

export { Tile };
export default ServiceFlow;
